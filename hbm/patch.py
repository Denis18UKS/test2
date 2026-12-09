#!/usr/bin/env python3
"""Apply fail-closed source patches to a matching upstream checkout."""
import pathlib, sys
root=pathlib.Path(sys.argv[1])
base=root/"src/main/java/com/hbm"
def replace(s, old, new):
    if s.count(old)!=1:
        raise RuntimeError("Unexpected upstream context: "+old[:100])
    return s.replace(old,new,1)
def method(s, signature, body):
    i=s.index(signature)
    if s.count(signature)!=1: raise RuntimeError(signature)
    start=s.index("{",i+len(signature))
    depth=1
    end=start+1
    while depth and end<len(s):
        depth+=(s[end]=="{")-(s[end]=="}")
        end+=1
    if depth: raise RuntimeError("Unbalanced method")
    return s[:start+1]+body+s[end-1:]
p=base/"tileentity/machine/storage/TileEntityBatterySocket.java"
s=p.read_text(encoding="utf-8")
s=replace(s,"\t\t\t\tif(this.damageTarget == 0) pickNewSCTarget();\n\t\t\t\tthis.damageTimer++;\n\t\t\t\tif(this.damageTimer >= this.damageTarget) discharge();","\t\t\t\t// Optimized edition: disable spontaneous SC discharge.")
s=replace(s,'\t\tif(mop.typeOfHit == mop.typeOfHit.BLOCK) {\n\t\t\tbeam.worldObj.func_147480_a(mop.blockX, mop.blockY, mop.blockZ, false);\n\t\t\texplodeDischarge(beam.worldObj, mop.hitVec.xCoord, mop.hitVec.yCoord, mop.hitVec.zCoord);\n\t\t}\n\n\t\tif(mop.typeOfHit == mop.typeOfHit.ENTITY) {\n\t\t\texplodeDischarge(beam.worldObj, mop.hitVec.xCoord, mop.hitVec.yCoord, mop.hitVec.zCoord);\n\t\t}', '\t\t// SC beam impact deliberately disabled.')
# Guard context; if upstream adds other callers, require manual review before release.
assert "protected void discharge()" in s and "world.playSoundEffect(x, y, z, \"hbm:entity.ufoBlast\"" in s
s=method(s,"public static void explodeDischarge(World world, double x, double y, double z)","\n\t\t// SC explosion and sound disabled together.\n\t")
s=method(s,"protected void discharge()","\n\t\t// No discharge beams, damage, particles or explosion sounds.\n\t")
assert "fluctuate();" in s and "hbm:entity.ufoBlast" not in s and "vnt.explode()" not in s
p.write_text(s,encoding="utf-8")
p=base/"handler/atmosphere/AtmosphereBlob.java"
s=p.read_text(encoding="utf-8")
s=replace(s,"import java.util.Stack;","import java.util.ArrayDeque;")
s=replace(s,"private boolean executing;","private volatile boolean executing;")
s=replace(s,"} catch (RejectedExecutionException e) {\n\t\t\t\t\t\tMainRegistry", "} catch (RejectedExecutionException e) {\n\t\t\t\t\t\texecuting = false;\n\t\t\t\t\t\tMainRegistry")
s=replace(s,"Stack<ThreeInts> stack = new Stack<>();","ArrayDeque<ThreeInts> stack = new ArrayDeque<>();")
s=replace(s,"final int maxSize = this.getBlobMaxRadius();","final int maxSize = this.getBlobMaxRadius();\n\t\tfinal int maxSizeSquared = maxSize * maxSize;\n\t\tfinal ThreeInts rootPosition = this.getRootPosition();\n\t\tfinal World scanWorld = handler.getWorld();")
s=replace(s,"isPositionAllowed(handler.getWorld(), searchNextPosition)","isPositionAllowed(scanWorld, searchNextPosition)")
s=replace(s,"searchNextPosition.getDistanceSquared(this.getRootPosition()) <= maxSize * maxSize","searchNextPosition.getDistanceSquared(rootPosition) <= maxSizeSquared")
p.write_text(s,encoding="utf-8")
print("Source patches applied; game tests still required.")

import runpy
runpy.run_path(str(pathlib.Path(__file__).with_name('sectional.py')),run_name='__main__')

runpy.run_path(str(pathlib.Path(__file__).with_name("inspection")/"integrate.py"),run_name="__main__")
