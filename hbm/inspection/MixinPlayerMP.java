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
@Mixin(EntityPlayerMP.class)
public abstract class MixinPlayerMP {
    @Inject(method={"attackEntityFrom","func_70097_a"},at=@At("HEAD"),cancellable=true,require=1,remap=false)
    private void hbm$attackEntityFrom(DamageSource source,float amount,CallbackInfoReturnable<Boolean> ci){
        EntityPlayerMP e=(EntityPlayerMP)(Object)this;
        if(SpectatorState.active(e)){ci.setReturnValue(false);}
    }
    @Inject(method={"onDeath","func_70645_a"},at=@At("HEAD"),cancellable=true,require=1,remap=false)
    private void hbm$onDeath(DamageSource source,CallbackInfo ci){
        EntityPlayerMP e=(EntityPlayerMP)(Object)this;
        if(SpectatorState.active(e)){ci.cancel();}
    }
}
