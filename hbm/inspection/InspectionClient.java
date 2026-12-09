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
    public static void accept(InspectionPacket m){if(m.kind==0)leak=m;else if(m.kind==1)spectator=m;}
    private static boolean active(){
        Minecraft mc=Minecraft.getMinecraft();InspectionPacket s=spectator;
        return s!=null&&s.active&&mc.thePlayer!=null&&s.dimension==mc.thePlayer.dimension;
    }
    @SubscribeEvent public void disconnect(FMLNetworkEvent.ClientDisconnectionFromServerEvent e){leak=null;spectator=null;}
    @SubscribeEvent public void tick(TickEvent.ClientTickEvent e){
        Minecraft mc=Minecraft.getMinecraft();
        if(mc.thePlayer==null){applied=false;return;}
        if(active()){
            applied=true;mc.thePlayer.noClip=true;mc.thePlayer.capabilities.isFlying=true;mc.thePlayer.fallDistance=0;
            KeyBinding.setKeyBindState(mc.gameSettings.keyBindAttack.getKeyCode(),false);
            KeyBinding.setKeyBindState(mc.gameSettings.keyBindUseItem.getKeyCode(),false);
            KeyBinding.setKeyBindState(mc.gameSettings.keyBindDrop.getKeyCode(),false);
            if(mc.currentScreen instanceof GuiInventory)mc.displayGuiScreen(null);
        } else if(applied){mc.thePlayer.noClip=false;applied=false;}
    }
    @SubscribeEvent public void interact(PlayerInteractEvent e){if(e.entityPlayer.worldObj.isRemote&&active())e.setCanceled(true);}
    @SubscribeEvent public void mouse(MouseEvent e){if(active()&&(e.button==0||e.button==1||e.button==2))e.setCanceled(true);}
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
        if(p.markers.length>0){
            LeakMarker m=p.markers[0];double dist=Math.sqrt(mc.thePlayer.getDistanceSq(m.x+.5,m.y+.5,m.z+.5));
            e.left.add("X "+m.x+" Y "+m.y+" Z "+m.z+" | "+Math.round(dist)+" м");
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
            GL11.glDisable(GL11.GL_DEPTH_TEST);GL11.glDepthMask(false);GL11.glEnable(GL11.GL_BLEND);
            GL11.glBlendFunc(GL11.GL_SRC_ALPHA,GL11.GL_ONE_MINUS_SRC_ALPHA);
            for(LeakMarker m:p.markers)draw(m);
        }finally{GL11.glPopMatrix();GL11.glPopAttrib();}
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
        GL11.glColor4f(1f,g,.04f,.95f);GL11.glLineWidth(2f);
        GL11.glBegin(GL11.GL_LINE_LOOP);for(double[] a:v)GL11.glVertex3d(a[0],a[1],a[2]);GL11.glEnd();
    }
}
