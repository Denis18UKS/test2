#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1])/"src/main/java/com/hbm"
here=Path(__file__).parent
def change(path,old,new):
    p=root/path
    s=p.read_bytes().decode("utf-8")
    if "\r\n" in s:
        old=old.replace("\n","\r\n")
        new=new.replace("\n","\r\n")
    if s.count(old)!=1: raise RuntimeError("Inspection patch context: "+path+" "+old)
    p.write_bytes(s.replace(old,new,1).encode("utf-8"))
out=root/"inspection"
out.mkdir(exist_ok=True)
for p in here.glob("*.java"): (out/p.name).write_text(p.read_text(encoding="utf-8"),encoding="utf-8")
change("main/MainRegistry.java","PacketDispatcher.registerPackets();","PacketDispatcher.registerPackets();\n\t\tcom.hbm.inspection.InspectionServer.init();")
change("main/MainRegistry.java","event.registerServerCommand(new CommandReloadRecipes());","event.registerServerCommand(new CommandReloadRecipes());\n\t\tevent.registerServerCommand(new com.hbm.inspection.InspectionServer.LeakCommand());\n\t\tevent.registerServerCommand(new com.hbm.inspection.InspectionServer.GameModeCommand());")
change("main/ClientProxy.java","registerClientEventHandler(new ModEventHandlerClient());","registerClientEventHandler(new ModEventHandlerClient());\n\t\tregisterClientEventHandler(new com.hbm.inspection.InspectionClient());")
change("handler/atmosphere/ChunkAtmosphereHandler.java","private final int MAX_BLOB_RADIUS = 256;",'''private final int MAX_BLOB_RADIUS = 256;
	public AtmosphereBlob findInspectionBlob(World world, ThreeInts pos){
		AtmosphereBlob best=null;
		double distance=Double.MAX_VALUE;
		for(AtmosphereBlob b:getBlobsWithinRadius(world,pos,MAX_BLOB_RADIUS)){
			if(!(b.handler instanceof com.hbm.tileentity.machine.TileEntityAirPump))continue;
			double d=b.getRootPosition().getDistanceSquared(pos);
			if(d<distance){distance=d;best=b;}
		}
		return best;
	}
''')
print("Integrated HBM leak overlay and spectator emulation")
