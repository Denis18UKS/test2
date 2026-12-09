package com.hbm.inspection.mixin;
import com.hbm.inspection.SpectatorState;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityLivingBase;
import net.minecraft.entity.player.EntityPlayer;
import net.minecraft.entity.player.EntityPlayerMP;
import net.minecraft.util.DamageSource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
@Mixin(Entity.class)
public abstract class MixinEntity {
    @Inject(method={"moveEntity","func_70091_d"},at=@At("HEAD"),cancellable=true,require=1,remap=false)
    private void hbm$moveEntity(double x,double y,double z,CallbackInfo ci){
        Entity e=(Entity)(Object)this;
        if(SpectatorState.active(e)){e.noClip=true;}
    }
    @Inject(method={"isEntityInsideOpaqueBlock","func_70094_T"},at=@At("HEAD"),cancellable=true,require=1,remap=false)
    private void hbm$isEntityInsideOpaqueBlock(CallbackInfoReturnable<Boolean> ci){
        Entity e=(Entity)(Object)this;
        if(SpectatorState.active(e)){ci.setReturnValue(false);}
    }
    @Inject(method={"setFire","func_70015_d"},at=@At("HEAD"),cancellable=true,require=1,remap=false)
    private void hbm$setFire(int seconds,CallbackInfo ci){
        Entity e=(Entity)(Object)this;
        if(SpectatorState.active(e)){ci.cancel();}
    }
}
