import pathlib,json,struct,zlib
S={"common":"package flerken;\nimport java.util.*;\nimport net.minecraft.nbt.CompoundTag;\nimport net.minecraft.network.syncher.*;\nimport net.minecraft.server.level.*;\nimport net.minecraft.world.*;\nimport net.minecraft.world.entity.*;\nimport net.minecraft.world.entity.animal.Cat;\nimport net.minecraft.world.entity.item.ItemEntity;\nimport net.minecraft.world.entity.player.Player;\nimport net.minecraft.world.level.Level;\nimport net.minecraft.world.damagesource.DamageSource;\nimport net.minecraft.world.item.Items;\nimport net.minecraft.world.phys.Vec3;\nimport software.bernie.geckolib.animatable.GeoEntity;\nimport software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;\nimport software.bernie.geckolib.core.animation.*;\nimport software.bernie.geckolib.util.GeckoLibUtil;\npublic class Flerken extends Cat implements GeoEntity {\n public static EntityType<Flerken> TYPE;\n private static final EntityDataAccessor<Integer> ACTION=SynchedEntityData.defineId(Flerken.class,EntityDataSerializers.INT);\n private final AnimatableInstanceCache cache=GeckoLibUtil.createInstanceCache(this);\n private UUID target; private int ticks,cooldown; private int cell=-1;\n public Flerken(EntityType<? extends Cat> t,Level l){super(t,l);}\n @Override DEFINE_DATA\n @Override public AnimatableInstanceCache getAnimatableInstanceCache(){return cache;}\n @Override public void registerControllers(AnimatableManager.ControllerRegistrar c){\n c.add(new AnimationController<>(this,\"body\",3,s->s.setAndContinue(RawAnimation.begin().thenLoop(\"animation.flerken.\"+(entityData.get(ACTION)==1?\"swallow\":entityData.get(ACTION)==2?\"release\":isInSittingPose()?\"sit\":s.isMoving()?\"walk\":\"idle\")))));\n }\n @Override public Cat getBreedOffspring(ServerLevel l,AgeableMob other){return TYPE.create(l);}\n @Override public void addAdditionalSaveData(CompoundTag n){super.addAdditionalSaveData(n);n.putInt(\"PocketCell\",cell);n.putInt(\"Cooldown\",cooldown);}\n @Override public void readAdditionalSaveData(CompoundTag n){super.readAdditionalSaveData(n);cell=n.contains(\"PocketCell\")?n.getInt(\"PocketCell\"):-1;cooldown=n.getInt(\"Cooldown\");}\n private boolean eligible(Entity e){\n if(e==null||e==this||!e.isAlive()||e instanceof Flerken||e.isPassenger()||e.isVehicle())return false;\n if(e instanceof Player p && (!Pocket.players((ServerLevel)level())||p.isCreative()||p.isSpectator()||isOwnedBy(p)))return false;\n if(e instanceof TamableAnimal a && getOwnerUUID()!=null&&Objects.equals(a.getOwnerUUID(),getOwnerUUID()))return false;\n return e instanceof LivingEntity||e instanceof ItemEntity;\n }\n public boolean capture(Entity e){\n if(!(level() instanceof ServerLevel l)||l.dimension().equals(Pocket.KEY)||ticks>0||cooldown>0||!eligible(e)||distanceTo(e)>8)return false;\n if(e instanceof LivingEntity v&&!hasLineOfSight(v))return false;\n target=e.getUUID();ticks=24;entityData.set(ACTION,1);getNavigation().stop();return true;\n }\n public int release(){\n if(!(level() instanceof ServerLevel l)||cell<0||l.dimension().equals(Pocket.KEY))return 0;\n target=null;ticks=24;cooldown=60;entityData.set(ACTION,2);return Pocket.release(l,cell,position());\n }\n @Override public InteractionResult mobInteract(Player p,InteractionHand h){\n if(isOwnedBy(p)&&p.isShiftKeyDown()&&p.getItemInHand(h).isEmpty()){\n if(!level().isClientSide)release();return InteractionResult.sidedSuccess(level().isClientSide);}\n if(isOwnedBy(p)&&p.getItemInHand(h).is(Items.BLAZE_ROD)){\n if(level() instanceof ServerLevel l){Entity e=l.getEntities(this,getBoundingBox().inflate(8),this::eligible).stream().min(Comparator.comparingDouble(this::distanceToSqr)).orElse(null);if(e!=null)capture(e);}\n return InteractionResult.sidedSuccess(level().isClientSide);}\n return super.mobInteract(p,h);\n }\n @Override public void tick(){\n super.tick();if(!(level() instanceof ServerLevel l))return;\n if(cooldown>0)cooldown--;\n if(ticks>0){\n ticks--;\n if(target!=null){\n Entity e=l.getEntity(target);\n if(!eligible(e)||distanceTo(e)>10){target=null;ticks=0;entityData.set(ACTION,0);cooldown=30;return;}\n Vec3 d=position().add(0,.35,0).subtract(e.position());e.setDeltaMovement(d.normalize().scale(Math.min(.75,d.length()*.22)));e.hurtMarked=true;\n if(e instanceof LivingEntity v)getLookControl().setLookAt(v,30,30);\n if(ticks==0){if(distanceTo(e)<3){if(cell<0)cell=Pocket.allocate(l);if(cell>=0)Pocket.capture(l,cell,e);}target=null;cooldown=80;}\n }\n if(ticks==0)entityData.set(ACTION,0);\n }else if(cooldown==0&&isTame()&&!isOrderedToSit()&&tickCount%10==0){\n LivingEntity o=getOwner();if(o!=null&&o.tickCount-o.getLastHurtByMobTimestamp()<100&&o.getLastHurtByMob()!=null)capture(o.getLastHurtByMob());\n else if(getLastHurtByMob()!=null&&tickCount-getLastHurtByMobTimestamp()<100)capture(getLastHurtByMob());\n }\n }\n @Override public void die(DamageSource s){release();super.die(s);}\n}","pocket":"package flerken;\nimport java.util.*;\nimport java.nio.file.*;\nimport java.io.*;\nimport net.minecraft.core.*;\nimport net.minecraft.core.registries.Registries;\nimport net.minecraft.resources.*;\nimport net.minecraft.server.level.*;\nimport net.minecraft.world.entity.*;\nimport net.minecraft.world.entity.item.ItemEntity;\nimport net.minecraft.world.level.*;\nimport net.minecraft.world.level.storage.LevelResource;\nimport net.minecraft.world.level.block.Blocks;\nimport net.minecraft.world.phys.*;\npublic final class Pocket {\n public static final ResourceKey<Level> KEY=ResourceKey.create(Registries.DIMENSION,ID_EXPR);\n private static Path file(ServerLevel l){return l.getServer().getWorldPath(LevelResource.ROOT).resolve(\"flerken-pockets.properties\");}\n private static Properties read(ServerLevel l)throws IOException{Properties p=new Properties();Path f=file(l);if(Files.exists(f))try(InputStream in=Files.newInputStream(f)){p.load(in);}return p;}\n public static boolean players(ServerLevel l){try{return Boolean.parseBoolean(read(l).getProperty(\"allowPlayers\",\"false\"));}catch(IOException e){return false;}}\n public static synchronized int allocate(ServerLevel l){\n try{Properties p=read(l);int n=Integer.parseInt(p.getProperty(\"nextCell\",\"0\"));if(n<0||n>=1000000)return -1;\n p.setProperty(\"nextCell\",Integer.toString(n+1));p.putIfAbsent(\"allowPlayers\",\"false\");Path f=file(l),tmp=f.resolveSibling(f.getFileName()+\".tmp\");try(OutputStream out=Files.newOutputStream(tmp)){p.store(out,\"Do not reset nextCell\");}Files.move(tmp,f,StandardCopyOption.REPLACE_EXISTING);return n;}catch(Exception e){return -1;}}\n static BlockPos center(int n){return new BlockPos((n%1000)*64+32,80,(n/1000)*64+32);}\n private static String tag(int n){return \"flerken_cell_\"+n;}\n private static void room(ServerLevel l,int n){\n BlockPos c=center(n);if(l.getBlockState(c.below()).is(Blocks.PURPUR_BLOCK))return;\n for(int x=-7;x<=7;x++)for(int z=-7;z<=7;z++)for(int y=-1;y<=6;y++){boolean edge=Math.abs(x)==7||Math.abs(z)==7||y==6;if(y==-1||edge)l.setBlock(c.offset(x,y,z),(y==-1?Blocks.PURPUR_BLOCK:Blocks.BARRIER).defaultBlockState(),3);}\n for(int x:new int[]{-5,5})for(int z:new int[]{-5,5})l.setBlock(c.offset(x,0,z),Blocks.SEA_LANTERN.defaultBlockState(),3);\n }\n private static boolean tp(Entity e,ServerLevel to,Vec3 p){return e.teleportTo(to,p.x,p.y,p.z,Set.of(),e.getYRot(),e.getXRot());}\n public static boolean capture(ServerLevel from,int n,Entity e){ServerLevel dest=from.getServer().getLevel(KEY);if(dest==null)return false;room(dest,n);e.addTag(tag(n));boolean ok=tp(e,dest,Vec3.atBottomCenterOf(center(n)));if(!ok)e.removeTag(tag(n));return ok;}\n public static int release(ServerLevel to,int n,Vec3 pos){\n ServerLevel pocket=to.getServer().getLevel(KEY);if(pocket==null)return 0;BlockPos c=center(n);pocket.getChunkAt(c);int count=0;\n for(Entity e:pocket.getEntities((Entity)null,new AABB(c).inflate(8),v->v.getTags().contains(tag(n)))){e.removeTag(tag(n));if(tp(e,to,pos.add(0,0,1)))count++;else e.addTag(tag(n));}return count;}\n public static int escape(ServerPlayer p){if(!p.serverLevel().dimension().equals(KEY))return 0;ServerLevel out=p.getServer().overworld();if(!tp(p,out,Vec3.atBottomCenterOf(out.getSharedSpawnPos()).add(0,1,0)))return 0;for(String t:new ArrayList<>(p.getTags()))if(t.startsWith(\"flerken_cell_\"))p.removeTag(t);return 1;}\n}","fabric":"package flerken;\nimport net.fabricmc.api.ModInitializer;\nimport net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;\nimport net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;\nimport net.minecraft.core.Registry;\nimport net.minecraft.core.registries.BuiltInRegistries;\nimport net.minecraft.resources.ResourceLocation;\nimport net.minecraft.world.entity.*;\nimport net.minecraft.world.entity.animal.Cat;\nimport net.minecraft.world.item.*;\nimport net.minecraft.commands.Commands;\npublic class Init implements ModInitializer {\n public void onInitialize(){\n Flerken.TYPE=Registry.register(BuiltInRegistries.ENTITY_TYPE,new ResourceLocation(\"flerken\",\"flerken\"),EntityType.Builder.of(Flerken::new,MobCategory.CREATURE).sized(.6f,.7f).clientTrackingRange(10).build(\"flerken:flerken\"));\n FabricDefaultAttributeRegistry.register(Flerken.TYPE,Cat.createAttributes());\n Registry.register(BuiltInRegistries.ITEM,new ResourceLocation(\"flerken\",\"flerken_spawn_egg\"),new SpawnEggItem(Flerken.TYPE,0xc17a39,0x682d49,new Item.Properties()));\n CommandRegistrationCallback.EVENT.register((d,r,e)->d.register(Commands.literal(\"flerken\").then(Commands.literal(\"escape\").executes(c->Pocket.escape(c.getSource().getPlayerOrException())))));\n }\n}","neo":"package flerken;\nimport net.neoforged.fml.common.Mod;\nimport net.neoforged.bus.api.IEventBus;\nimport net.neoforged.neoforge.registries.*;\nimport net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;\nimport net.neoforged.neoforge.event.RegisterCommandsEvent;\nimport net.neoforged.neoforge.common.NeoForge;\nimport net.minecraft.core.registries.Registries;\nimport net.minecraft.resources.ResourceLocation;\nimport net.minecraft.world.entity.*;\nimport net.minecraft.world.entity.animal.Cat;\nimport net.minecraft.world.item.*;\nimport net.minecraft.commands.Commands;\n@Mod(\"flerken\")\npublic class Init{\n public Init(IEventBus bus){bus.addListener(this::register);bus.addListener(this::attributes);NeoForge.EVENT_BUS.addListener(this::commands);}\n private void register(RegisterEvent e){\n e.register(Registries.ENTITY_TYPE,h->{Flerken.TYPE=EntityType.Builder.of(Flerken::new,MobCategory.CREATURE).sized(.6f,.7f).clientTrackingRange(10).build(\"flerken:flerken\");h.register(ResourceLocation.fromNamespaceAndPath(\"flerken\",\"flerken\"),Flerken.TYPE);});\n e.register(Registries.ITEM,h->h.register(ResourceLocation.fromNamespaceAndPath(\"flerken\",\"flerken_spawn_egg\"),new SpawnEggItem(Flerken.TYPE,0xc17a39,0x682d49,new Item.Properties())));\n }\n private void attributes(EntityAttributeCreationEvent e){e.put(Flerken.TYPE,Cat.createAttributes().build());}\n private void commands(RegisterCommandsEvent e){e.getDispatcher().register(Commands.literal(\"flerken\").then(Commands.literal(\"escape\").executes(c->Pocket.escape(c.getSource().getPlayerOrException()))));}\n}","renderer":"package flerken;\nimport net.minecraft.resources.ResourceLocation;\nimport net.minecraft.client.renderer.entity.EntityRendererProvider;\nimport software.bernie.geckolib.model.DefaultedEntityGeoModel;\nimport software.bernie.geckolib.renderer.GeoEntityRenderer;\npublic class FlerkenRenderer extends GeoEntityRenderer<Flerken>{\n public FlerkenRenderer(EntityRendererProvider.Context c){super(c,new DefaultedEntityGeoModel<Flerken>(ID_EXPR));shadowRadius=.35f;}\n}","fc":"package flerken;\nimport net.fabricmc.api.ClientModInitializer;\nimport net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;\npublic class ClientInit implements ClientModInitializer {public void onInitializeClient(){EntityRendererRegistry.register(Flerken.TYPE,FlerkenRenderer::new);}}","nc":"package flerken;\nimport net.neoforged.api.distmarker.Dist;\nimport net.neoforged.fml.common.EventBusSubscriber;\nimport net.neoforged.bus.api.SubscribeEvent;\nimport net.neoforged.neoforge.client.event.EntityRenderersEvent;\n@EventBusSubscriber(modid=\"flerken\",bus=EventBusSubscriber.Bus.MOD,value=Dist.CLIENT)\npublic class ClientInit {@SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers e){e.registerEntityRenderer(Flerken.TYPE,FlerkenRenderer::new);}}"}

def put(p,d):
 p=pathlib.Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(d if isinstance(d,bytes) else d.encode())
def js(p,d):put(p,json.dumps(d,indent=2,ensure_ascii=False))
bones=[]
def bone(n,pivot,parent=None):
 b={'name':n,'pivot':pivot,'cubes':[]}
 if parent:b['parent']=parent
 bones.append(b);return b
def cube(b,o,s,uv):b['cubes'].append({'origin':o,'size':s,'uv':uv})
bone('root',[0,0,0])
b=bone('body',[0,7,0],'root');cube(b,[-2,5,-4],[4,5,9],[0,0])
b=bone('head',[0,8,-4],'body');cube(b,[-2.5,7,-8],[5,4,4],[0,15]);cube(b,[-2.4,11,-7],[1.5,2,1],[20,15]);cube(b,[.9,11,-7],[1.5,2,1],[20,15])
b=bone('jaw',[0,7,-6],'head');cube(b,[-1.8,6.6,-8.6],[3.6,1,2.4],[0,25])
for name,x,z in [('front_l',-1.6,-3),('front_r',.2,-3),('back_l',-1.6,3),('back_r',.2,3)]:
 b=bone(name,[x+.7,5,z+.7],'root');cube(b,[x,0,z],[1.4,5,1.4],[24,0])
b=bone('tail',[0,8,4],'body');cube(b,[-.6,7.4,4],[1.2,1.2,6],[24,10])
for i in range(6):
 x=(i%3-1)*.65;y=7.1+(i//3)*.65;parent='jaw'
 for j in range(3):
  n=f'tentacle_{i}_{j}';z=-8.5-j*3
  b=bone(n,[x,y,z],parent);cube(b,[x-.35,y-.35,z-3],[.7,.7,3],[40,0]);parent=n
geo={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.flerken','texture_width':64,'texture_height':32,'visible_bounds_width':5,'visible_bounds_height':3,'visible_bounds_offset':[0,1,0]},'bones':bones}]}
anims={}
for name in ['idle','walk','sit','swallow','release']:
 a={'loop':True,'animation_length':1.2,'bones':{f'tentacle_{i}_0':{'scale':[.001,.001,.001]} for i in range(6)}}
 if name=='walk':
  for k,n in enumerate(['front_l','front_r','back_l','back_r']):
   v=25 if k in [0,3] else -25
   a['bones'][n]={'rotation':{'0.0':[v,0,0],'0.6':[-v,0,0],'1.2':[v,0,0]}}
 if name=='sit':
  a['bones']['body']={'position':[0,-2,0]}
  for n in ['front_l','front_r','back_l','back_r']:a['bones'][n]={'rotation':[65,0,0]}
 if name in ['swallow','release']:
  a['bones']={'jaw':{'rotation':{'0.0':[0,0,0],'0.25':[42,0,0],'0.9':[42,0,0],'1.2':[0,0,0]}}}
  for i in range(6):
   for j in range(3):
    n=f'tentacle_{i}_{j}';v=(i%3-1)*24;w=(i//3*2-1)*14
    a['bones'][n]={'rotation':{'0.0':[w,v,0],'0.6':[-w,v+10,0],'1.2':[w,v,0]}}
    if j==0:a['bones'][n]['scale']={'0.0':[.001,.001,.001],'0.3':[1,1,1],'0.9':[1,1,1],'1.2':[.001,.001,.001]}
 anims['animation.flerken.'+name]=a
animation={'format_version':'1.8.0','animations':anims}
def chunk(t,d):return struct.pack('!I',len(d))+t+d+struct.pack('!I',zlib.crc32(t+d)&0xffffffff)
rows=[]
for y in range(32):
 row=bytearray([0])
 for x in range(64):
  c=(128,45,79,255) if x>=40 else (183,90,35,255) if (x+y//2)%7<2 else (232,151,73,255)
  if y in (20,21) and x in (4,8):c=(30,72,35,255)
  row.extend(c)
 rows.append(row)
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',64,32,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')
js('models/flerken.geo.json',geo);js('models/flerken.animation.json',animation);put('models/flerken.png',png)
for neo in [False,True]:
 root='neoforge' if neo else 'fabric'
 src=root+'/src/main/java/flerken/'
 res=root+'/src/main/resources/'
 f=S['common'].replace('DEFINE_DATA','protected void defineSynchedData(SynchedEntityData.Builder b){super.defineSynchedData(b);b.define(ACTION,0);}' if neo else 'protected void defineSynchedData(){super.defineSynchedData();entityData.define(ACTION,0);}')
 if neo:
  f=f.replace('software.bernie.geckolib.core.animatable.instance','software.bernie.geckolib.animatable.instance').replace('software.bernie.geckolib.core.animation','software.bernie.geckolib.animation')
 put(src+'Flerken.java',f)
 factory='ResourceLocation.fromNamespaceAndPath' if neo else 'new ResourceLocation'
 put(src+'Pocket.java',S['pocket'].replace('ID_EXPR',factory+'("flerken","pocket")'))
 put(src+'FlerkenRenderer.java',S['renderer'].replace('ID_EXPR',factory+'("flerken","flerken")'))
 put(src+'Init.java',S['neo' if neo else 'fabric']);put(src+'ClientInit.java',S['nc' if neo else 'fc'])
 put(root+'/settings.gradle',"""pluginManagement { repositories { maven { url='https://maven.fabricmc.net/' }; maven { url='https://maven.neoforged.net/releases' }; gradlePluginPortal(); mavenCentral() } }
rootProject.name='flerken-"""+root+"'")
 put(root+'/gradle.properties','org.gradle.jvmargs=-Xmx3G\norg.gradle.daemon=false\n')
 repos="repositories { mavenCentral(); maven { url='https://dl.cloudsmith.io/public/geckolib3/geckolib/maven/' }; maven { url='https://maven.fabricmc.net/' } }\n"
 if neo:
  put(root+'/build.gradle',"""plugins { id 'java-library'; id 'net.neoforged.moddev' version '2.0.107' }
group='flerken'
version='0.1.0-alpha'
java.toolchain.languageVersion=JavaLanguageVersion.of(21)
base.archivesName='flerken-neoforge-1.21.1'
neoForge { version='21.1.250'; mods { flerken { sourceSet sourceSets.main } } }
"""+repos+"""dependencies { implementation 'software.bernie.geckolib:geckolib-neoforge-1.21.1:4.7.5' }
""")
  put(res+'META-INF/neoforge.mods.toml','''modLoader="javafml"
loaderVersion="[4,)"
license="All Rights Reserved"
[[mods]]
modId="flerken"
version="0.1.0-alpha"
displayName="Flerken - Pocket Universe"
[[dependencies.flerken]]
modId="neoforge"
type="required"
versionRange="[21.1.250,)"
ordering="NONE"
side="BOTH"
[[dependencies.flerken]]
modId="minecraft"
type="required"
versionRange="[1.21.1,1.21.2)"
ordering="NONE"
side="BOTH"
[[dependencies.flerken]]
modId="geckolib"
type="required"
versionRange="[4.7.5,5)"
ordering="AFTER"
side="BOTH"
''')
 else:
  put(root+'/build.gradle',"""plugins { id 'fabric-loom' version '1.7.4' }
group='flerken'
version='0.1.0-alpha'
java.toolchain.languageVersion=JavaLanguageVersion.of(17)
base.archivesName='flerken-fabric-1.20.1'
"""+repos+"""dependencies {
 minecraft 'com.mojang:minecraft:1.20.1'
 mappings loom.officialMojangMappings()
 modImplementation 'net.fabricmc:fabric-loader:0.16.10'
 modImplementation 'net.fabricmc.fabric-api:fabric-api:0.92.2+1.20.1'
 modImplementation 'software.bernie.geckolib:geckolib-fabric-1.20.1:4.4.9'
}
""")
  js(res+'fabric.mod.json',dict(schemaVersion=1,id='flerken',version='0.1.0-alpha',name='Flerken - Pocket Universe',environment='*',entrypoints={'main':['flerken.Init'],'client':['flerken.ClientInit']},depends={'fabricloader':'>=0.16.0','minecraft':'1.20.1','java':'>=17','fabric-api':'*','geckolib':'>=4.4.9'}))
 js(res+'pack.mcmeta',{'pack':{'pack_format':34 if neo else 15,'description':'Flerken'}})
 js(res+'data/flerken/dimension/pocket.json',{'type':'minecraft:overworld','generator':{'type':'minecraft:flat','settings':{'biome':'minecraft:the_void','layers':[],'structure_overrides':[],'features':False,'lakes':False}}})
 js(res+'assets/flerken/models/item/flerken_spawn_egg.json',{'parent':'minecraft:item/template_spawn_egg'})
 for lang,label in [('en_us','Flerken'),('ru_ru','Флеркен')]:
  js(res+'assets/flerken/lang/'+lang+'.json',{'entity.flerken.flerken':label,'item.flerken.flerken_spawn_egg':label+(' Spawn Egg' if lang=='en_us' else ' — яйцо призыва')})
 js(res+'assets/flerken/geo/entity/flerken.geo.json',geo);js(res+'assets/flerken/animations/entity/flerken.animation.json',animation);put(res+'assets/flerken/textures/entity/flerken.png',png)
put('CHANGELOG.txt','0.1.0-alpha: Experimental cat entity, animated tentacles, pocket rooms, capture/release, escape, spawn egg. Not game-tested. Natural spawns, egg reproduction, variants, offline release and DEV GUI not implemented.\n')
put('README.md','Flerken experimental alpha. Install matching GeckoLib and Fabric API on Fabric. Summon /summon flerken:flerken. Tame with fish. Owner right-click with blaze rod captures nearest eligible target; crouch + empty hand releases. Player capture disabled by default (allowPlayers=true in world/flerken-pockets.properties); /flerken escape returns a player to overworld spawn. Test on a new world only. Import models/flerken.geo.json and animation JSON into Blockbench Web. Generated geometry was not edited in Blockbench Web.\n')
