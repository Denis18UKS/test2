package com.hbm.inspection;

import java.util.*;
import com.hbm.handler.ThreeInts;
import com.hbm.handler.atmosphere.AtmosphereBlob;
import com.hbm.handler.atmosphere.ChunkAtmosphereManager;
import cpw.mods.fml.common.FMLCommonHandler;
import cpw.mods.fml.common.eventhandler.SubscribeEvent;
import cpw.mods.fml.common.gameevent.TickEvent;
import cpw.mods.fml.common.gameevent.PlayerEvent;
import cpw.mods.fml.common.network.NetworkRegistry;
import cpw.mods.fml.common.network.simpleimpl.SimpleNetworkWrapper;
import cpw.mods.fml.relauncher.Side;
import net.minecraft.command.*;
import net.minecraft.entity.player.*;
import net.minecraft.util.*;
import net.minecraft.world.WorldSettings.GameType;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.item.ItemTossEvent;
import net.minecraftforge.event.entity.player.*;
import net.minecraftforge.event.world.BlockEvent;

public final class InspectionServer {
    private static final SimpleNetworkWrapper NET=NetworkRegistry.INSTANCE.newSimpleChannel("hbm_inspect");
    private static final Map<UUID,Watching> WATCH=new HashMap<>();
    private static final Map<UUID,Observer> OBS=new java.util.concurrent.ConcurrentHashMap<>();
    private static final LeakMarker[] EMPTY=new LeakMarker[0];
    public static void init(){
        NET.registerMessage(InspectionPacket.Handler.class,InspectionPacket.class,0,Side.CLIENT);
        InspectionServer server=new InspectionServer();
        MinecraftForge.EVENT_BUS.register(server);FMLCommonHandler.instance().bus().register(server);
    }
    private static void send(EntityPlayerMP p,int kind,boolean on,String status,LeakMarker[] markers) {
        NET.sendTo(new InspectionPacket(kind,p.dimension,on,status,markers),p);
    }
    private static void say(ICommandSender p,String s){p.addChatMessage(new ChatComponentText(s));}
    private static final class Watching{
        final AtmosphereBlob blob;final int dim;String last="";
        Watching(AtmosphereBlob b,int d){blob=b;dim=d;}
    }
    private static void stopWatch(EntityPlayerMP p,boolean notify){
        Watching old=WATCH.remove(p.getUniqueID());if(old!=null)old.blob.setLeakDiagnostics(false);
        if(notify)send(p,0,false,"",EMPTY);
    }
    public static final class LeakCommand extends CommandBase{
        @Override public String getCommandName(){return "hbmleak";}
        @Override public String getCommandUsage(ICommandSender s){return "/hbmleak [on|off|x y z]";}
        @Override public int getRequiredPermissionLevel(){return 2;}
        @Override public void processCommand(ICommandSender s,String[] args){
            EntityPlayerMP p=getCommandSenderAsPlayer(s);
            if((args.length==0 && WATCH.containsKey(p.getUniqueID()))||(args.length==1 && "off".equalsIgnoreCase(args[0]))){
                stopWatch(p,true);say(p,"HBM: диагностика выключена.");return;
            }
            int x=MathHelper.floor_double(p.posX),y=MathHelper.floor_double(p.posY),z=MathHelper.floor_double(p.posZ);
            if(args.length==3){x=parseInt(s,args[0]);y=parseInt(s,args[1]);z=parseInt(s,args[2]);}
            else if(args.length!=0 && !(args.length==1 && "on".equalsIgnoreCase(args[0])))throw new WrongUsageException(getCommandUsage(s));
            AtmosphereBlob b=ChunkAtmosphereManager.proxy.findInspectionBlob(p.worldObj,new ThreeInts(x,y,z));
            if(b==null){say(p,"HBM: активный воздушный клапан в радиусе 256 блоков не найден.");return;}
            stopWatch(p,false);WATCH.put(p.getUniqueID(),new Watching(b,p.dimension));b.setLeakDiagnostics(true);
            ThreeInts root=b.getRootPosition();
            say(p,"HBM: клапан "+root.x+", "+root.y+", "+root.z+". Красный — вероятное отверстие, янтарный — граница проверки.");
            publishWatch(p,WATCH.get(p.getUniqueID()),true);
        }
    }
    private static void publishWatch(EntityPlayerMP p,Watching w,boolean force){
        LeakMarker[] ms=w.blob.getLeakMarkers();String status=w.blob.getLeakDiagnosticStatus();
        send(p,0,true,status,ms);
        StringBuilder k=new StringBuilder();for(LeakMarker m:ms)k.append(m.x).append(',').append(m.y).append(',').append(m.z).append(':').append(m.quality).append(';');
        String key=k.toString();
        if(force||!key.equals(w.last)){
            if(force||!w.blob.isCalculating()){
                say(p,"HBM: "+status);
                for(LeakMarker m:ms)say(p,(m.quality==2?"Утечка":m.quality==1?"Вероятное отверстие":"Граница проверки")+" X="+m.x+" Y="+m.y+" Z="+m.z+" ("+Math.round(Math.sqrt(p.getDistanceSq(m.x+.5,m.y+.5,m.z+.5)))+" м)");
                w.last=key;
            }
        }
    }
    public static boolean isObserver(EntityPlayer p){return p!=null && !p.worldObj.isRemote && OBS.containsKey(p.getUniqueID());}
    private static final class Observer{
        final GameType mode;final boolean invisible,clip,fly,allow,immune,edit;
        final double x,y,z;final int dim;
        Observer(EntityPlayerMP p){mode=p.theItemInWorldManager.getGameType();invisible=p.isInvisible();clip=p.noClip;
            fly=p.capabilities.isFlying;allow=p.capabilities.allowFlying;immune=p.capabilities.disableDamage;edit=p.capabilities.allowEdit;
            x=p.posX;y=p.posY;z=p.posZ;dim=p.dimension;}
    }
    private static void enforce(EntityPlayerMP p){
        p.noClip=true;p.setInvisible(true);p.capabilities.allowFlying=true;p.capabilities.isFlying=true;
        p.capabilities.disableDamage=true;p.capabilities.allowEdit=false;p.fallDistance=0;
    }
    private static void enter(EntityPlayerMP p){
        if(!OBS.containsKey(p.getUniqueID())){
            OBS.put(p.getUniqueID(),new Observer(p));p.closeScreen();
        }
        enforce(p);p.sendPlayerAbilities();send(p,1,true,"",EMPTY);
        say(p,"HBM: наблюдатель (отдельное состояние, Mixin). /gamemode 0, 1 или 2 — выход.");
    }
    private static void exit(EntityPlayerMP p,boolean restoreMode,boolean notify){
        Observer o=OBS.remove(p.getUniqueID());if(o==null)return;
        p.noClip=o.clip;p.setInvisible(o.invisible);
        if(restoreMode)p.setGameType(o.mode);
        if(!o.clip && !p.worldObj.getCollidingBoundingBoxes(p,p.boundingBox).isEmpty()){
            // Return to the entry point when exiting inside a wall. Cross-dimension exit is handled separately.
            if(p.dimension==o.dim)p.setPositionAndUpdate(o.x,o.y,o.z);
            else {ChunkCoordinates q=p.worldObj.getSpawnPoint();p.setPositionAndUpdate(q.posX+.5,q.posY+1,q.posZ+.5);}
        }
        if(restoreMode){p.capabilities.allowFlying=o.allow;p.capabilities.isFlying=o.fly;p.capabilities.disableDamage=o.immune;p.capabilities.allowEdit=o.edit;}
        p.fallDistance=0;p.sendPlayerAbilities();if(notify)send(p,1,false,"",EMPTY);
    }
    public static final class GameModeCommand extends CommandGameMode{
        @Override public void processCommand(ICommandSender sender,String[] args){
            if(args.length==0){super.processCommand(sender,args);return;}
            String mode=args[0].toLowerCase(Locale.ROOT);
            if(mode.equals("3")||mode.equals("spectator")||mode.equals("sp")){
                EntityPlayerMP p=args.length>=2?getPlayer(sender,args[1]):getCommandSenderAsPlayer(sender);
                enter(p);if(p!=sender)say(sender,"HBM: режим наблюдателя включён для "+p.getCommandSenderName());return;
            }
            if(Arrays.asList("0","1","2","survival","creative","adventure","s","c","a").contains(mode)){
                EntityPlayerMP p=args.length>=2?getPlayer(sender,args[1]):getCommandSenderAsPlayer(sender);
                exit(p,true,true);
            }
            super.processCommand(sender,args);
        }
        @Override public List addTabCompletionOptions(ICommandSender s,String[] args){
            if(args.length==1)return getListOfStringsMatchingLastWord(args,"survival","creative","adventure","spectator","3");
            return super.addTabCompletionOptions(s,args);
        }
    }
    private static boolean active(EntityPlayer p){return isObserver(p);}
    @SubscribeEvent public void playerTick(TickEvent.PlayerTickEvent e){
        if(e.player.worldObj.isRemote || !(e.player instanceof EntityPlayerMP))return;
        EntityPlayerMP p=(EntityPlayerMP)e.player;
        if(active(p)){
            if(p.theItemInWorldManager.getGameType()!=OBS.get(p.getUniqueID()).mode)exit(p,false,true);
            else enforce(p);
        }
        if(e.phase!=TickEvent.Phase.END || p.ticksExisted%20!=0)return;
        Watching w=WATCH.get(p.getUniqueID());
        if(w!=null){
            if(w.dim!=p.dimension||w.blob.isDisposed()||!p.canCommandSenderUseCommand(2,"hbmleak"))stopWatch(p,true);
            else publishWatch(p,w,false);
        }
    }
    @SubscribeEvent public void logout(PlayerEvent.PlayerLoggedOutEvent e){
        if(e.player instanceof EntityPlayerMP){EntityPlayerMP p=(EntityPlayerMP)e.player;stopWatch(p,false);exit(p,true,false);}
    }
    @SubscribeEvent public void dimension(PlayerEvent.PlayerChangedDimensionEvent e){
        if(e.player instanceof EntityPlayerMP){EntityPlayerMP p=(EntityPlayerMP)e.player;stopWatch(p,true);exit(p,true,true);}
    }
    @SubscribeEvent public void respawn(PlayerEvent.PlayerRespawnEvent e){
        if(e.player instanceof EntityPlayerMP){EntityPlayerMP p=(EntityPlayerMP)e.player;stopWatch(p,true);exit(p,true,true);}
    }
    @SubscribeEvent public void interact(PlayerInteractEvent e){if(active(e.entityPlayer))e.setCanceled(true);}
    @SubscribeEvent public void attack(AttackEntityEvent e){if(active(e.entityPlayer))e.setCanceled(true);}
    @SubscribeEvent public void useEntity(EntityInteractEvent e){if(active(e.entityPlayer))e.setCanceled(true);}
    @SubscribeEvent public void pickup(EntityItemPickupEvent e){if(active(e.entityPlayer))e.setCanceled(true);}
    @SubscribeEvent public void toss(ItemTossEvent e){if(e.player!=null&&active(e.player)&&e.player.inventory.addItemStackToInventory(e.entityItem.getEntityItem()))e.setCanceled(true);}
    @SubscribeEvent public void breakBlock(BlockEvent.BreakEvent e){if(active(e.getPlayer()))e.setCanceled(true);}
    @SubscribeEvent(priority=cpw.mods.fml.common.eventhandler.EventPriority.HIGHEST) public void damage(LivingAttackEvent e){if(e.entityLiving instanceof EntityPlayer&&active((EntityPlayer)e.entityLiving))e.setCanceled(true);}
}
