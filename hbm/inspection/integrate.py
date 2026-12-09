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
for p in here.glob("*.java"):
    dest=out/"mixin"/p.name if p.name.startswith("Mixin") else out/p.name
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(p.read_text(encoding="utf-8"),encoding="utf-8")
resources=root.parents[2]/"resources"
(resources/"hbm.spectator.mixins.json").write_text((here/"hbm.spectator.mixins.json").read_text(encoding="utf-8"),encoding="utf-8")
gradle=root.parents[4]/"build.gradle"
with gradle.open("a",encoding="utf-8") as g:
    g.write("""
repositories {
    maven { url = 'https://repo.spongepowered.org/maven/' }
    maven { url = 'https://maven.ntmr.dev/proxy/' }
}
configurations { hbmMixin }
dependencies {
    hbmMixin('org.spongepowered:mixin:0.7.11-SNAPSHOT') { transitive = false }
    compileOnly('org.spongepowered:mixin:0.7.11-SNAPSHOT') { transitive = false }
}
compileJava.options.compilerArgs += ['-proc:none']
jar {
    from({ configurations.hbmMixin.collect { zipTree(it) } }) {
        exclude 'META-INF/MANIFEST.MF', 'META-INF/*.SF', 'META-INF/*.RSA', 'META-INF/*.DSA'
    }
    manifest {
        attributes 'TweakClass': 'org.spongepowered.asm.launch.MixinTweaker',
                   'TweakOrder': '0',
                   'MixinConfigs': 'hbm.spectator.mixins.json',
                   'ForceLoadAsMod': 'true',
                   'FMLCorePluginContainsFMLMod': 'true'
    }
}
""")
change("main/ModEventHandler.java","public void onLivingUpdate(LivingUpdateEvent event) {","public void onLivingUpdate(LivingUpdateEvent event) {\n\t\tif(com.hbm.inspection.SpectatorState.active(event.entityLiving))return;")
change("main/ModEventHandler.java","public void onPlayerTick(TickEvent.PlayerTickEvent event) {","public void onPlayerTick(TickEvent.PlayerTickEvent event) {\n\t\tif(com.hbm.inspection.SpectatorState.active(event.player))return;")
change("main/MainRegistry.java","PacketDispatcher.registerPackets();","PacketDispatcher.registerPackets();\n\t\tcom.hbm.inspection.InspectionServer.init();")
change("main/MainRegistry.java","event.registerServerCommand(new CommandReloadRecipes());","event.registerServerCommand(new CommandReloadRecipes());\n\t\tevent.registerServerCommand(new com.hbm.inspection.InspectionServer.LeakCommand());\n\t\tevent.registerServerCommand(new com.hbm.inspection.InspectionServer.GameModeCommand());")
change("main/ClientProxy.java","registerClientEventHandler(new ModEventHandlerClient());","registerClientEventHandler(new ModEventHandlerClient());\n\t\tregisterClientEventHandler(new com.hbm.inspection.InspectionClient());")
change("handler/atmosphere/ChunkAtmosphereHandler.java","private final int MAX_BLOB_RADIUS = 256;",'''private final int MAX_BLOB_RADIUS = 256;
	public AtmosphereBlob findInspectionBlob(World world, ThreeInts pos){
		AtmosphereBlob best=null;
		double distance=Double.MAX_VALUE;
		// Choose a placed vent even when no gas is currently supplied.
		com.hbm.tileentity.machine.TileEntityAirPump nearest=null;
		for(Object obj:world.loadedTileEntityList){
			if(!(obj instanceof com.hbm.tileentity.machine.TileEntityAirPump))continue;
			com.hbm.tileentity.machine.TileEntityAirPump pump=(com.hbm.tileentity.machine.TileEntityAirPump)obj;
			if(pump.isInvalid())continue;
			double dx=(double)pump.xCoord-pos.x,dy=(double)pump.yCoord-pos.y,dz=(double)pump.zCoord-pos.z;
			double d=dx*dx+dy*dy+dz*dz;
			if(d<distance){distance=d;nearest=pump;}
		}
		if(nearest!=null)nearest.ensureInspectionRegistration();
		distance=Double.MAX_VALUE;
		for(AtmosphereBlob b:getBlobsWithinRadius(world,pos,MAX_BLOB_RADIUS)){
			if(!(b.handler instanceof com.hbm.tileentity.machine.TileEntityAirPump))continue;
			ThreeInts root=b.getRootPosition();
			double dx=(double)root.x-pos.x,dy=(double)root.y-pos.y,dz=(double)root.z-pos.z;
			double d=dx*dx+dy*dy+dz*dz;
			if(d<distance){distance=d;best=b;}
		}
		return best;
	}
''')
print("Integrated HBM leak overlay and spectator emulation")
