package com.hbm.inspection;
import java.util.UUID;
import net.minecraft.entity.Entity;
import net.minecraft.entity.player.EntityPlayer;
public final class SpectatorState {
    public static volatile UUID clientObserver;
    public static boolean active(Entity e){
        if(!(e instanceof EntityPlayer)||e.worldObj==null)return false;
        EntityPlayer p=(EntityPlayer)e;
        return e.worldObj.isRemote?p.getUniqueID().equals(clientObserver):InspectionServer.isObserver(p);
    }
}
