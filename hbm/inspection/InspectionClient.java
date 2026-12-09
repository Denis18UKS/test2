package com.hbm.inspection;

import cpw.mods.fml.common.eventhandler.SubscribeEvent;
import cpw.mods.fml.common.gameevent.TickEvent;
import cpw.mods.fml.common.network.FMLNetworkEvent;
import cpw.mods.fml.relauncher.Side;
import cpw.mods.fml.relauncher.SideOnly;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.inventory.GuiInventory;
import net.minecraft.client.settings.KeyBinding;
import net.minecraft.entity.EntityLivingBase;
import net.minecraftforge.client.event.*;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import org.lwjgl.opengl.GL11;

@SideOnly(Side.CLIENT)
public final class InspectionClient {
    private static volatile InspectionPacket leak,spectator;
    private boolean applied;
    private float oldFlySpeed=.05f,flySpeed=.05f;
    public static void accept(InspectionPacket m){if(m.kind==0)leak=m;else if(m.kind==1)spectator=m;}
    private static boolean active(){
        Minecraft mc=Minecraft.getMinecraft();InspectionPacket s=spectator;
        return s!=null&&s.active&&mc.thePlayer!=null&&s.dimension==mc.thePlayer.dimension;
    }
    @SubscribeEvent public void disconnect(FMLNetworkEvent.ClientDisconnectionFromServerEvent e){leak=null;spectator=null;SpectatorState.clientObserver=null;}
    @SubscribeEvent public void tick(TickEvent.ClientTickEvent e){
        Minecraft mc=Minecraft.getMinecraft();
        if(mc.thePlayer==null){applied=false;SpectatorState.clientObserver=null;return;}
        if(active()){
            if(!applied){oldFlySpeed=mc.thePlayer.capabilities.getFlySpeed();flySpeed=oldFlySpeed;}
            applied=true;SpectatorState.clientObserver=mc.thePlayer.getUniqueID();mc.thePlayer.noClip=true;mc.thePlayer.capabilities.allowFlying=true;mc.thePlayer.capabilities.setFlySpeed(flySpeed);mc.thePlayer.capabilities.isFlying=true;mc.thePlayer.fallDistance=0;
            KeyBinding.setKeyBindState(mc.gameSettings.keyBindAttack.getKeyCode(),false);
            KeyBinding.setKeyBindState(mc.gameSettings.keyBindUseItem.getKeyCode(),false);
            KeyBinding.setKeyBindState(mc.gameSettings.keyBindDrop.getKeyCode(),false);
            if(mc.currentScreen instanceof GuiInventory)mc.displayGuiScreen(null);
        } else if(applied){mc.thePlayer.noClip=false;mc.thePlayer.capabilities.setFlySpeed(oldFlySpeed);SpectatorState.clientObserver=null;applied=false;}
    }
    @SubscribeEvent public void interact(PlayerInteractEvent e){if(e.entityPlayer.worldObj.isRemote&&active())e.setCanceled(true);}
    @SubscribeEvent public void mouse(MouseEvent e){if(!active())return;if(e.dwheel!=0){flySpeed=Math.max(.005f,Math.min(.2f,flySpeed*(e.dwheel>0?1.2f:1f/1.2f)));e.setCanceled(true);}else if(e.button==0||e.button==1||e.button==2)e.setCanceled(true);}
    @SubscribeEvent public void renderSelf(RenderPlayerEvent.Pre e){if(active()&&e.entityPlayer==Minecraft.getMinecraft().thePlayer)e.setCanceled(true);}
    @SubscribeEvent public void overlay(RenderGameOverlayEvent.Pre e){
        if(!active())return;
        switch(e.type){case HOTBAR:case CROSSHAIRS:case HEALTH:case ARMOR:case FOOD:case AIR:case EXPERIENCE:case HELMET:e.setCanceled(true);break;default:break;}
    }
    @SubscribeEvent public void label(RenderGameOverlayEvent.Text e){
        if(active())e.left.add("HBM: Наблюдатель /gamemode 0, 1, 2");
        InspectionPacket p=leak;Minecraft mc=Minecraft.getMinecraft();
        if(p==null||!p.active||mc.thePlayer==null||p.dimension!=mc.thePlayer.dimension)return;
        e.left.add("HBM: "+p.status);
        for(LeakMarker m:p.markers){double dist=Math.sqrt(mc.thePlayer.getDistanceSq(m.x+.5,m.y+.5,m.z+.5));
            e.left.add((m.quality==0?"§6":"§c")+"X "+m.x+" Y "+m.y+" Z "+m.z+" | "+Math.round(dist)+" м");
        }
    }
    @SubscribeEvent public void render(RenderWorldLastEvent e){
        InspectionPacket p=leak;Minecraft mc=Minecraft.getMinecraft();
        if(p==null||!p.active||mc.thePlayer==null||p.dimension!=mc.thePlayer.dimension||p.markers.length==0)return;
        EntityLivingBase view=mc.renderViewEntity;if(view==null)return;
        double vx=view.lastTickPosX+(view.posX-view.lastTickPosX)*e.partialTicks;
        double vy=view.lastTickPosY+(view.posY-view.lastTickPosY)*e.partialTicks;
        double vz=view.lastTickPosZ+(view.posZ-view.lastTickPosZ)*e.partialTicks;
        GL11.glPushAttrib(GL11.GL_ALL_ATTRIB_BITS);GL11.glPushMatrix();
        try{
            GL11.glTranslated(-vx,-vy,-vz);
            GL11.glDisable(GL11.GL_TEXTURE_2D);GL11.glDisable(GL11.GL_LIGHTING);GL11.glDisable(GL11.GL_CULL_FACE);
            GL11.glDisable(GL11.GL_DEPTH_TEST);GL11.glDisable(GL11.GL_ALPHA_TEST);GL11.glDisable(GL11.GL_FOG);GL11.glDepthMask(false);GL11.glEnable(GL11.GL_BLEND);
            GL11.glBlendFunc(GL11.GL_SRC_ALPHA,GL11.GL_ONE_MINUS_SRC_ALPHA);
            for(LeakMarker m:p.markers){draw(m);if(m.quality==0){draw(new LeakMarker(m.x,m.y,m.z,3,0));draw(new LeakMarker(m.x,m.y,m.z,5,0));}drawLabel(mc,m);}
        }finally{GL11.glPopMatrix();GL11.glPopAttrib();}
    }
    private static void drawLabel(Minecraft mc,LeakMarker m){
        GL11.glPushMatrix();
        try{
            GL11.glTranslated(m.x+.5,m.y+1.3,m.z+.5);
            GL11.glRotatef(-net.minecraft.client.renderer.entity.RenderManager.instance.playerViewY,0,1,0);
            GL11.glRotatef(net.minecraft.client.renderer.entity.RenderManager.instance.playerViewX,1,0,0);
            GL11.glScalef(-.035f,-.035f,.035f);
            GL11.glEnable(GL11.GL_TEXTURE_2D);
            String label="X "+m.x+" Y "+m.y+" Z "+m.z;
            mc.fontRenderer.drawStringWithShadow(label,-mc.fontRenderer.getStringWidth(label)/2,0,m.quality==0?0xffbd36:0xff4848);
            GL11.glDisable(GL11.GL_TEXTURE_2D);
        }finally{GL11.glPopMatrix();}
    }
    private static void draw(LeakMarker m){
        double x=m.x,y=m.y,z=m.z;
        double[][] v;
        // A red transparent sheet in the actual air cell, perpendicular to the recorded path.
        if(m.side<2){double a=y+.5;v=new double[][]{{x,a,z},{x+1,a,z},{x+1,a,z+1},{x,a,z+1}};}
        else if(m.side<4){double a=z+.5;v=new double[][]{{x,y,a},{x+1,y,a},{x+1,y+1,a},{x,y+1,a}};}
        else {double a=x+.5;v=new double[][]{{a,y,z},{a,y,z+1},{a,y+1,z+1},{a,y+1,z}};}
        float g=m.quality==0?.65f:.04f;
        GL11.glColor4f(1f,g,.035f,m.quality==2?.58f:.32f);
        GL11.glBegin(GL11.GL_QUADS);for(double[] a:v)GL11.glVertex3d(a[0],a[1],a[2]);GL11.glEnd();
        GL11.glColor4f(1f,g,.04f,.95f);GL11.glLineWidth(4f);
        GL11.glBegin(GL11.GL_LINE_LOOP);for(double[] a:v)GL11.glVertex3d(a[0],a[1],a[2]);GL11.glEnd();
    }
}
