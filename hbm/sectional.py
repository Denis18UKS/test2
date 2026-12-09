#!/usr/bin/env python3
"""Sectional atmosphere integration for X5853, applied after patch.py's original fixes."""
import pathlib, sys
root=pathlib.Path(sys.argv[1])
base=root/"src/main/java/com/hbm"
def replace(s,old,new):
    if s.count(old)!=1: raise RuntimeError("Unexpected upstream context: "+old[:100])
    return s.replace(old,new,1)
def method(s,signature,body):
    if s.count(signature)!=1: raise RuntimeError(signature)
    i=s.index(signature); start=s.index("{",i+len(signature)); depth=1; end=start+1
    while depth and end<len(s):
        depth+=(s[end]=="{")-(s[end]=="}"); end+=1
    if depth: raise RuntimeError("Unbalanced method")
    return s[:start+1]+body+s[end-1:]
def write(p,s): p.write_text(s,encoding="utf-8")
p=base/"handler/atmosphere/AtmosphereBlob.java"
s=p.read_text(encoding="utf-8")
start=s.index("\t// Graph containing the enclosed area")
end=s.index("\tpublic boolean isPositionAllowed(",start)
s=s[:start]+"\tprotected IAtmosphereProvider handler;\n"+(pathlib.Path(__file__).parent/"SectionalBlob.inc").read_text(encoding="utf-8")+"\n"+s[end:]
start=s.index("\t/**\n\t * Adds a block position to the blob")
end=s.index("\tpublic void decompress(",start)
s=s[:start]+s[end:]
s=replace(s,"if(y < 0 || y > 256) return false;","if(y < 0 || y >= 256) return false;")
s=replace(s,"public void checkGrowth() {\n\t\tWorld world", "public void checkGrowth() {\n\t\tif(!ready) return;\n\t\tWorld world")
s=replace(s,"int oldMeta = entry.getValue();\n\t\t\tBlock block", "int oldMeta = entry.getValue();\n\t\t\tif(!loaded(world,pos.x,pos.z)) {iterator.remove();continue;}\n\t\t\tBlock block")
s=replace(s,"plants.put(new ThreeInts(x, y, z), world.getBlockMetadata(x, y, z));","if(contains(x,y,z)) { ThreeInts p=new ThreeInts(x,y,z); plants.put(p,world.getBlockMetadata(x,y,z)); sensitive.add(p); }")
write(p,s)
write(base/"handler/atmosphere/SectionMask.java",(pathlib.Path(__file__).parent/"SectionMask.java").read_text(encoding="utf-8"))
write(base/"handler/atmosphere/SectionFrontier.java",(pathlib.Path(__file__).parent/"SectionFrontier.java").read_text(encoding="utf-8"))
p=base/"handler/atmosphere/ChunkAtmosphereHandler.java"
s=p.read_text(encoding="utf-8")
s=replace(s,"private final int MAX_BLOB_RADIUS = 256;",'''private final int MAX_BLOB_RADIUS = 256;
	private final HashMap<Integer,ArrayDeque<AtmosphereBlob>> scanQueues=new HashMap<>();
	void queueBlob(AtmosphereBlob blob) {
		ArrayDeque<AtmosphereBlob> q=scanQueues.get(blob.handler.getWorld().provider.dimensionId);
		if(q!=null && !blob.scheduled) {blob.scheduled=true;q.addLast(blob);}
	}
	private void tickScans(World world) {
		ArrayDeque<AtmosphereBlob> q=scanQueues.get(world.provider.dimensionId);
		if(q==null) return;
		long deadline=System.nanoTime()+2_000_000L;
		for(int i=0;i<8 && !q.isEmpty() && System.nanoTime()<deadline;i++) {
			AtmosphereBlob blob=q.pollFirst();
			if(blob==null)break;
			blob.scheduled=false;
			if(blob.canReuseRoom() && blob.unlimitedRoom()) {
				HashMap<IAtmosphereProvider,AtmosphereBlob> map=worldBlobs.get(world.provider.dimensionId);
				if(map!=null){
					for(AtmosphereBlob other:map.values())if(blob.reuseRoom(other))break;
					if(blob.canReuseRoom())for(AtmosphereBlob other:map.values())if(blob.joinRunning(other))break;
				}
			}
			if(blob.step(deadline,256))queueBlob(blob);
		}
	}
	public void receiveChunkChanged(World world,int cx,int cz) {
		if(world.isRemote)return;
		HashMap<IAtmosphereProvider,AtmosphereBlob> blobs=worldBlobs.get(world.provider.dimensionId);
		if(blobs!=null) for(AtmosphereBlob blob:blobs.values())blob.chunkChanged(cx,cz);
	}
''')
s=replace(s,"if(blob.contains(pos)) {\n\t\t\t\tdouble pressure = blob.handler.getFluidPressure();","if(blob.contains(pos)) {\n\t\t\t\tdouble pressure = blob.handler.getFluidPressure();\n\t\t\t\tif(pressure==0)continue;")
s=replace(s,"if(blob.contains(pos)) {\n\t\t\t\tinBlobs.add(blob);","if(blob.contains(pos) && blob.handler.getFluidPressure()!=0) {\n\t\t\t\tinBlobs.add(blob);")
s=replace(s,"if(blob.contains(pos)) {\n\t\t\t\treturn true;","if(blob.contains(pos) && blob.handler.getFluidPressure()!=0) {\n\t\t\t\treturn true;")
s=replace(s,"blob.addBlock(handler.getRootPosition());\n\t\t\tblobs.put(handler, blob);","blobs.put(handler, blob);\n\t\t\thandler.onBlobCreated(blob);\n\t\t\tblob.addBlock(handler.getRootPosition());")
s=replace(s,"blobs.remove(handler);","if(blobs!=null){AtmosphereBlob blob=blobs.remove(handler);if(blob!=null)blob.dispose();}")
s=method(s,"public void onSealableChange(World world, ThreeInts pos, IBlockSealable sealable, List<AtmosphereBlob> nearbyBlobs)",'''
		if(world.isRemote)return;
		boolean opens=!sealable.isSealed(world,pos.x,pos.y,pos.z);
		for(AtmosphereBlob blob:nearbyBlobs)blob.geometryChanged(pos,!opens,opens,ForgeDirection.UP);
	''')
s=method(s,"private void onBlockPlaced(World world, ThreeInts pos)",'''
		boolean sealed=AtmosphereBlob.isBlockSealed(world,pos);
		for(AtmosphereBlob blob:getBlobsWithinRadius(world,pos,MAX_BLOB_RADIUS+1)) {
			blob.geometryChanged(pos,sealed,!sealed,ForgeDirection.UP);
			if(!sealed)blob.refreshSensitive(pos);
		}
	''')
s=method(s,"private void onBlockRemoved(World world, ThreeInts pos)",'''
		for(AtmosphereBlob blob:getBlobsWithinRadius(world,pos,MAX_BLOB_RADIUS+1)) {
			ForgeDirection dir=ForgeDirection.UP;
			for(ForgeDirection d:ForgeDirection.VALID_DIRECTIONS)if(blob.contains(pos.getPositionAtOffset(d))){dir=d;break;}
			blob.geometryChanged(pos,false,true,dir);
		}
	''')
s=replace(s,"worldBlobs.put(event.world.provider.dimensionId, new HashMap<>());","worldBlobs.put(event.world.provider.dimensionId, new HashMap<>());\n\t\tscanQueues.put(event.world.provider.dimensionId,new ArrayDeque<>());")
s=replace(s,"worldBlobs.remove(event.world.provider.dimensionId);","worldBlobs.remove(event.world.provider.dimensionId);\n\t\tscanQueues.remove(event.world.provider.dimensionId);")
s=replace(s,"tickTerraforming(tick.world);","tickScans(tick.world);\n\t\ttickTerraforming(tick.world);")
s=replace(s,"HashMap<IAtmosphereProvider, AtmosphereBlob> blobs = worldBlobs.get(tick.world.provider.dimensionId);\n\t\tfor","HashMap<IAtmosphereProvider, AtmosphereBlob> blobs = worldBlobs.get(tick.world.provider.dimensionId);\n\t\tif(blobs==null)return;\n\t\tfor")
s=replace(s,"return getBlobsWithinRadius(world, pos, MAX_BLOB_RADIUS);","return getBlobsWithinRadius(world, pos, MAX_BLOB_RADIUS+1);")
s=replace(s,"if(blob.getRootPosition().getDistanceSquared(pos) <= radiusSqr) {","if(blob.unlimitedRoom() || blob.getRootPosition().getDistanceSquared(pos) <= radiusSqr) {")
# Explosions also invalidate pending / failed scans; no need to test published geometry.
start=s.index("\t\t\tfor(ThreeInts pos : pair.value)")
end=s.index("\n\t\t}\n\n\t\texplosions.clear();",start)
s=s[:start]+'''			for(ThreeInts pos:pair.value)for(AtmosphereBlob blob:nearbyBlobs)
				blob.geometryChanged(pos,false,true,ForgeDirection.UP);'''+s[end:]
write(p,s)
p=base/"handler/atmosphere/ChunkAtmosphereManager.java"
s=p.read_text(encoding="utf-8")
s=replace(s,"public static ChunkAtmosphereHandler proxy = new ChunkAtmosphereHandler();",'''public static ChunkAtmosphereHandler proxy = new ChunkAtmosphereHandler();

    @SubscribeEvent
    public void onChunkLoad(net.minecraftforge.event.world.ChunkEvent.Load event) {
        proxy.receiveChunkChanged(event.world,event.getChunk().xPosition,event.getChunk().zPosition);
    }
    @SubscribeEvent
    public void onChunkUnload(net.minecraftforge.event.world.ChunkEvent.Unload event) {
        proxy.receiveChunkChanged(event.world,event.getChunk().xPosition,event.getChunk().zPosition);
    }
''')
write(p,s)
p=base/"tileentity/machine/TileEntityAirPump.java"
s=p.read_text(encoding="utf-8")
s=replace(s,"} else {\n\t\t\t\t\t\t\tcurrentBlob = null;\n\t\t\t\t\t\t}","}")
s=replace(s,"if(currentBlob == null) {\n\t\t\t\t\t\t// Venting to vacuum","if(currentBlob == null || currentBlob.hasConfirmedLeak()) {\n\t\t\t\t\t\t// Venting to vacuum; do not vent while geometry is being checked.")
s=replace(s,"if(registered) {\n\t\t\t\t\tChunkAtmosphereManager.proxy.unregisterAtmosphere(this);\n\t\t\t\t\tregistered = false;\n\t\t\t\t\tcurrentBlob = null;\n\t\t\t\t\tairFill = 0;\n\t\t\t\t\twasteFill = 0;\n\t\t\t\t}","if(registered) {\n\t\t\t\t\t// Gas depletion does not invalidate room geometry.\n\t\t\t\t\tairFill=0; wasteFill=0;\n\t\t\t\t}")
s=replace(s,"public void invalidate() {\n\t\tsuper.invalidate();","public void onChunkUnload() {\n\t\tif(registered) {ChunkAtmosphereManager.proxy.unregisterAtmosphere(this);registered=false;currentBlob=null;}\n\t\tsuper.onChunkUnload();\n\t}\n\n\t@Override\n\tpublic void invalidate() {\n\t\tsuper.invalidate();")
s=replace(s,"if(airFill < 1) airFill = 1;","if(airFill < 0) airFill = 0;")
# The top face is the gas outlet; the housing itself is not a gas cell.
s=replace(s,"return new ThreeInts(xCoord, yCoord, zCoord);","return new ThreeInts(xCoord, yCoord + 1, zCoord);")
s=replace(s,"getAtmosphere(worldObj, xCoord, yCoord, zCoord)","getAtmosphere(worldObj, xCoord, yCoord + 1, zCoord)")
s=replace(s,"private AtmosphereBlob currentBlob;","private AtmosphereBlob currentBlob;\n\tprivate boolean clientSealed;\n\tprivate int clientSealState;")
s=replace(s,"buf.writeInt(onTicks);","buf.writeInt(onTicks);\n\t\tbuf.writeByte(currentBlob==null?0:currentBlob.isReady()?1:currentBlob.hasConfirmedLeak()?2:currentBlob.isCalculating()?3:4);")
s=replace(s,"onTicks = buf.readInt();","onTicks = buf.readInt();\n\t\tclientSealState = buf.readUnsignedByte();\n\t\tclientSealed = clientSealState==1;")
s=replace(s,"return airFill > 1;","return worldObj.isRemote ? clientSealed : currentBlob != null && currentBlob.isReady();")
s=replace(s,"public boolean hasSeal() {",'''public int getSealState() {return worldObj.isRemote?clientSealState:currentBlob==null?0:currentBlob.isReady()?1:currentBlob.hasConfirmedLeak()?2:currentBlob.isCalculating()?3:4;}\n\n\tpublic void ensureInspectionRegistration() {
		if(!worldObj.isRemote && !registered) {
			ChunkAtmosphereManager.proxy.registerAtmosphere(this);
			registered=true;
		}
	}

	public boolean hasSeal() {''')
write(p,s)
p=base/"blocks/generic/BlockAirPump.java"
s=p.read_text(encoding="utf-8")
s=replace(s,"public boolean isSealed(World world, int x, int y, int z) {\n\t\treturn false;","public boolean isSealed(World world, int x, int y, int z) {\n\t\treturn true;")
s=replace(s,"} else if(!pump.hasSeal()) {","} else if(pump.getSealState()==3) {\n\t\t\ttext.add(EnumChatFormatting.GOLD + \"Проверка герметичности...\");\n\t\t} else if(pump.getSealState()==0 || pump.getSealState()==4) {\n\t\t\ttext.add(EnumChatFormatting.GOLD + \"Герметичность не определена (/hbmleak)\");\n\t\t} else if(!pump.hasSeal()) {")
write(p,s)
print("Sectional atmosphere integrated; Minecraft smoke tests required.")
