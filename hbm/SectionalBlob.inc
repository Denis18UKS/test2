
	// World and block access are performed exclusively on the server tick.
	// Retain the completed geometry even when the pump runs out of gas.
	private volatile SectionMask volume = new SectionMask();
	private SectionMask observedOpen = new SectionMask();
	private SectionMask observed = new SectionMask();
	private SectionMask nextVolume, nextObserved;
	private final ArrayDeque<Iterator<ThreeInts>> effects = new ArrayDeque<>();
	private Set<ThreeInts> sensitive = new HashSet<>();
	private Set<ThreeInts> nextSensitive;
	private LinkedHashMap<ThreeInts,Integer> nextPlants;
	private LinkedHashMap<ThreeInts,Integer> plants = new LinkedHashMap<>();
	private int[] queue;
	private int head, tail, queuedCells;
	private ThreeInts scanRoot, leakPos;
	private int diagnosticUsers;
	private SectionMask[] parents;
	private ThreeInts traceEnd, unknownBoundary, unknownParent;
	private boolean unknownChunk, confirmedLeak;
	public boolean hasConfirmedLeak(){return confirmedLeak&&!isCalculating();}
	private int examined;
	private com.hbm.inspection.LeakMarker[] markers=new com.hbm.inspection.LeakMarker[0];
	private String diagnosticStatus="Нет результата";
	public boolean isDisposed(){return disposed;}
	public void setLeakDiagnostics(boolean enabled){
		if(enabled){if(diagnosticUsers++==0&&!ready&&!isCalculating())request();else if(diagnosticUsers==1&&isCalculating()&&parents==null)request();}
		else diagnosticUsers=Math.max(0,diagnosticUsers-1);
	}
	public com.hbm.inspection.LeakMarker[] getLeakMarkers(){
		if(!ready && markers.length==0){ThreeInts p=unknownBoundary!=null?unknownBoundary:traceEnd!=null?traceEnd:getRootPosition();return new com.hbm.inspection.LeakMarker[]{new com.hbm.inspection.LeakMarker(p.x,p.y,p.z,1,0)};}
		return markers;
	}
	public String getLeakDiagnosticStatus(){
		return disposed?"Клапан отключён":isCalculating()?"Расчёт: "+examined+" блоков":ready?"Герметично: "+volume.size()+" блоков":diagnosticStatus;
	}
	private void parent(int x,int y,int z,int dir){
		if(parents!=null)for(int i=0;i<3;i++)if((dir&(1<<i))!=0)parents[i].add(x,y,z);
	}
	private int parentDirection(int x,int y,int z){
		int d=0;for(int i=0;i<3;i++)if(parents[i].contains(x,y,z))d|=1<<i;return d;
	}
	private void captureDiagnostic(boolean sealed,boolean realLeak,String reason){
		markers=new com.hbm.inspection.LeakMarker[0];
		diagnosticStatus=sealed?"Герметично":realLeak?"Негерметично: вероятные отверстия":("Проверка не завершена: "+reason);
		if(sealed)return;
		if(realLeak&&runDepress&&leakPos!=null){
			markers=new com.hbm.inspection.LeakMarker[]{new com.hbm.inspection.LeakMarker(leakPos.x,leakPos.y,leakPos.z,depressDir.ordinal(),2)};
			diagnosticStatus="Утечка после изменения стены";
			return;
		}
		if(diagnosticUsers==0||parents==null||traceEnd==null)return;
		if(!realLeak && unknownBoundary!=null){markers=new com.hbm.inspection.LeakMarker[]{new com.hbm.inspection.LeakMarker(unknownBoundary.x,unknownBoundary.y,unknownBoundary.z,1,0)};return;}
		// Backtrack a bounded portion of the already computed path, without new world reads.
		// Narrow cross sections are candidates, not proven unique holes.
		int x=traceEnd.x,y=traceEnd.y,z=traceEnd.z;
		java.util.ArrayList<com.hbm.inspection.LeakMarker> best=new java.util.ArrayList<>();
		int bestScore=1;
		for(int n=0;n<1024;n++){
			if(x==scanRoot.x&&y==scanRoot.y&&z==scanRoot.z)break;
			int d=parentDirection(x,y,z);if(d>5)break;
			ForgeDirection dir=ForgeDirection.VALID_DIRECTIONS[d];
			int score=0;
			for(ForgeDirection f:ForgeDirection.VALID_DIRECTIONS){
				if(f==dir||f==dir.getOpposite())continue;
				int a=x+f.offsetX,c=y+f.offsetY,k=z+f.offsetZ;
				if(nextObserved.contains(a,c,k)&&!nextVolume.contains(a,c,k)&&loaded(handler.getWorld(),a,k))score++;
			}
			int dx=x-scanRoot.x,dy=y-scanRoot.y,dz=z-scanRoot.z;
			if(score>=2&&dx*dx+dy*dy+dz*dz>1&&score>=bestScore){
				if(score>bestScore){best.clear();bestScore=score;}
				if(best.size()==6)best.remove(0);
				best.add(new com.hbm.inspection.LeakMarker(x,y,z,d,1));
			}
			x+=dir.offsetX;y+=dir.offsetY;z+=dir.offsetZ;
		}
		if(best.isEmpty()){
			markers=new com.hbm.inspection.LeakMarker[]{new com.hbm.inspection.LeakMarker(traceEnd.x,traceEnd.y,traceEnd.z,0,0)};
			diagnosticStatus="Путь воздуха найден; точное отверстие не определено";
		}else{
			java.util.Collections.reverse(best);
			markers=best.toArray(new com.hbm.inspection.LeakMarker[best.size()]);
			if(!realLeak)diagnosticStatus="Вероятный выход воздуха; граница чанков/лимита";
		}
	}
	private boolean dirty, disposed;
	private volatile boolean ready;
	boolean scheduled;
	private boolean executing;
	public boolean runDepress;
	public ForgeDirection depressDir = ForgeDirection.UP;
	private static final int MAX_CELLS = 8_000_000;
	private static final int MAX_FRONTIER = 1 << 20;
	private static final java.util.concurrent.ConcurrentHashMap<Block,Boolean> fullBounds = new java.util.concurrent.ConcurrentHashMap<>();

	public AtmosphereBlob(IAtmosphereProvider handler) { this.handler=handler; }

	public boolean isCalculating() { return dirty || executing; }
	public boolean isReady() { return ready; }
	private boolean loaded(World w,int x,int z) {
		return !(w instanceof WorldServer) || ((WorldServer)w).getChunkProvider().chunkExists(x>>4,z>>4);
	}
	private boolean relevant(SectionMask mask,ThreeInts pos) {
		return mask!=null && mask.contains(pos.x,pos.y,pos.z);
	}
	private void request() {
		if(disposed) return;
		dirty=true; ready=false;confirmedLeak=false;
		markers=new com.hbm.inspection.LeakMarker[0];
		ChunkAtmosphereManager.proxy.queueBlob(this);
	}
	public void invalidateAt(ThreeInts pos,boolean depress,ForgeDirection dir) {
		if(disposed) return;
		if(!pos.equals(getRootPosition()) && !relevant(observed,pos) && !relevant(nextObserved,pos)) return;
		if(depress && ready) { runDepress=true; depressDir=dir; leakPos=pos; }
		request();
	}
	public void geometryChanged(ThreeInts pos,boolean sealed,boolean depress,ForgeDirection dir) {
		if(disposed)return;
		if(pos.equals(getRootPosition())){request();return;}
		boolean currentScan=relevant(nextObserved,pos);
		if(!currentScan && !relevant(observed,pos))return;
		boolean wasOpen=relevant(currentScan?nextVolume:observedOpen,pos);
		if(wasOpen==!sealed) return;
		invalidateAt(pos,depress,dir);
	}
	public void refreshSensitive(ThreeInts pos) {
		if(!contains(pos) && !relevant(nextVolume,pos))return;
		World w=handler.getWorld();
		if(!loaded(w,pos.x,pos.z))return;
		Block b=w.getBlock(pos.x,pos.y,pos.z);
		if(isSensitive(b)) {
			if(contains(pos)) sensitive.add(pos);
			if(relevant(nextVolume,pos)) nextSensitive.add(pos);
		}
		if(b instanceof IGrowable) {
			int meta=w.getBlockMetadata(pos.x,pos.y,pos.z);
			if(contains(pos)) plants.put(pos,meta);
			if(relevant(nextVolume,pos)) nextPlants.put(pos,meta);
		}
	}
	public void chunkChanged(int cx,int cz) {
		if(observed.touchesChunk(cx,cz) || (nextObserved!=null && nextObserved.touchesChunk(cx,cz))) request();
	}
	public void dispose() {
		disposed=true; ready=false; dirty=false; executing=false;
		queue=null; nextVolume=null; nextObserved=null; nextSensitive=null; nextPlants=null;
		effects.clear(); parents=null;traceEnd=null;markers=new com.hbm.inspection.LeakMarker[0];
		volume=new SectionMask(); observed=new SectionMask(); observedOpen=new SectionMask(); sensitive.clear(); plants.clear();
	}
	public void addBlock(int x,int y,int z) { addBlock(new ThreeInts(x,y,z)); }
	public void addBlock(ThreeInts pos) {
		if(pos.equals(getRootPosition())) { request(); return; }
		invalidateAt(pos,runDepress,depressDir);
	}
	public ThreeInts getRootPosition() { return handler.getRootPosition(); }
	public boolean contains(ThreeInts pos) { return contains(pos.x,pos.y,pos.z); }
	public boolean contains(int x,int y,int z) { return ready && volume.contains(x,y,z); }
	public int getBlobSize() { return ready ? volume.size() : 0; }
	public void removeBlock(ThreeInts pos) { invalidateAt(pos,false,ForgeDirection.UP); }
	public void clearBlob() {
		ready=false; dirty=false; executing=false;
		if(!sensitive.isEmpty()) effects.add(sensitive.iterator());
		sensitive=new HashSet<>(); plants=new LinkedHashMap<>();
		volume=new SectionMask(); queue=null; nextVolume=null; nextObserved=null;
		nextPlants=null; nextSensitive=null; parents=null;traceEnd=null;markers=new com.hbm.inspection.LeakMarker[0];
		ChunkAtmosphereManager.proxy.queueBlob(this);
	}
	public Set<ThreeInts> getLocations() {
		final SectionMask snapshot=ready?volume:new SectionMask();
		return java.util.Collections.unmodifiableSet(new java.util.AbstractSet<ThreeInts>() {
			public int size() {return snapshot.size();}
			public boolean contains(Object o) {
				if(!(o instanceof ThreeInts))return false;
				ThreeInts p=(ThreeInts)o; return snapshot.contains(p.x,p.y,p.z);
			}
			public Iterator<ThreeInts> iterator() {
				final Iterator<int[]> it=snapshot.iterator();
				return new Iterator<ThreeInts>() {
					public boolean hasNext(){return it.hasNext();}
					public ThreeInts next(){int[] p=it.next(); return new ThreeInts(p[0],p[1],p[2]);}
				};
			}
		});
	}
	private int pack(int x,int y,int z) {
		return ((x-scanRoot.x+512)<<18) | ((z-scanRoot.z+512)<<8) | y;
	}
	private boolean push(int x,int y,int z) {
		if(queuedCells==queue.length) {
			if(queue.length>=MAX_FRONTIER) return false;
			int[] bigger=new int[queue.length*2];
			for(int i=0;i<queuedCells;i++) bigger[i]=queue[(head+i)&(queue.length-1)];
			queue=bigger; head=0; tail=queuedCells;
		}
		queue[tail]=pack(x,y,z); tail=(tail+1)&(queue.length-1); queuedCells++;
		return true;
	}
	private int pop() {int p=queue[head]; head=(head+1)&(queue.length-1); queuedCells--; return p;}
	private void begin() {
		dirty=false; executing=true; scanRoot=getRootPosition();
		nextVolume=new SectionMask(); nextObserved=new SectionMask();
		parents=diagnosticUsers>0?new SectionMask[]{new SectionMask(),new SectionMask(),new SectionMask()}:null;
		traceEnd=null;unknownBoundary=null;unknownParent=null;unknownChunk=false;examined=0;
		nextSensitive=new HashSet<>(); nextPlants=new LinkedHashMap<>();
		queue=new int[1024]; head=tail=queuedCells=0;
		World w=handler.getWorld();
		if(scanRoot.y<0 || scanRoot.y>=256 || !loaded(w,scanRoot.x,scanRoot.z)) {
			finish(false,false,"root unavailable"); return;
		}
		nextObserved.add(scanRoot.x,scanRoot.y,scanRoot.z);
		if(handler instanceof com.hbm.tileentity.machine.TileEntityAirPump && !isPositionAllowed(w,scanRoot)){traceEnd=scanRoot;finish(false,false,"выход клапана перекрыт");return;}
		nextVolume.add(scanRoot.x,scanRoot.y,scanRoot.z);
		push(scanRoot.x,scanRoot.y,scanRoot.z);
	}
	private void finish(boolean sealed,boolean realLeak,String reason) {
		captureDiagnostic(sealed,realLeak,reason);
		parents=null;traceEnd=null;
		observed=nextObserved; observedOpen=nextVolume;
		if(sealed || realLeak) {
			if(!sensitive.isEmpty()) effects.add(sensitive.iterator());
			volume=sealed?nextVolume:new SectionMask();
			sensitive=sealed?nextSensitive:new HashSet<ThreeInts>();
			plants=sealed?nextPlants:new LinkedHashMap<ThreeInts,Integer>();
		}
		ready=sealed; confirmedLeak=realLeak; executing=false; queue=null;
		nextVolume=null; nextObserved=null; nextSensitive=null; nextPlants=null;
		if(sealed) handler.onBlobCreated(this);
		else if(realLeak && runDepress && leakPos!=null) decompress(leakPos,depressDir);
		else if(!realLeak) MainRegistry.logger.warn("Atmosphere at "+getRootPosition()+": "+reason);
		runDepress=false; leakPos=null;
	}
	private boolean isSensitive(Block b) {
		return b instanceof IGrowable || b instanceof net.minecraftforge.common.IPlantable
			|| b instanceof net.minecraft.block.BlockTorch || b instanceof net.minecraft.block.BlockFire
			|| b==net.minecraft.init.Blocks.water || b==net.minecraft.init.Blocks.flowing_water;
	}
	private void track(World world,int x,int y,int z) {
		Block b=world.getBlock(x,y,z);
		if(isSensitive(b)) {
			ThreeInts pos=new ThreeInts(x,y,z); nextSensitive.add(pos);
			if(b instanceof IGrowable) {
				Integer old=plants.get(pos);
				nextPlants.put(pos,old==null?world.getBlockMetadata(x,y,z):old);
			}
		}
	}
	/** Bounded breadth-first traversal. No asynchronous World access. */
	boolean step(long deadline,int limit) {
		if(disposed) return false;
		try {
			if(dirty) begin();
			World w=handler.getWorld();
			int radius=getBlobMaxRadius(), radius2=radius*radius;
			for(int n=0; executing && n<limit && System.nanoTime()<deadline;n++) {
				if(queuedCells==0) {if(unknownChunk){traceEnd=unknownParent;finish(false,false,"незагруженная граница");}else finish(true,false,""); break;}
				int p=pop();
				int x=scanRoot.x+(p>>18)-512, y=p&255, z=scanRoot.z+((p>>8)&1023)-512;
				if(!loaded(w,x,z)) {finish(false,false,"chunk unloaded"); break;}
				examined++; if(parents!=null)traceEnd=new ThreeInts(x,y,z);
				track(w,x,y,z);
				for(ForgeDirection d:ForgeDirection.VALID_DIRECTIONS) {
					int a=x+d.offsetX,b=y+d.offsetY,c=z+d.offsetZ;
					if(b<0 || b>=256) {finish(false,true,"world boundary"); break;}
					if(!nextObserved.add(a,b,c)) continue;
					if(!loaded(w,a,c)) {if(!unknownChunk){unknownChunk=true;unknownBoundary=new ThreeInts(a,b,c);unknownParent=new ThreeInts(x,y,z);}continue;}
					if(!isPositionAllowed(w,new ThreeInts(a,b,c))) continue;
					int dx=a-scanRoot.x,dy=b-scanRoot.y,dz=c-scanRoot.z;
					if(dx*dx+dy*dy+dz*dz>radius2) {finish(false,true,"radius boundary"); break;}
					if(nextVolume.size()>=MAX_CELLS || !push(a,b,c)) {finish(false,false,"scan memory safety limit"); break;}
					nextVolume.add(a,b,c);
					parent(a,b,c,d.getOpposite().ordinal());
				}
			}
			// Only previously sensitive blocks need atmosphere-loss effects; no full volume sweep.
			for(int i=0;!isCalculating() && i<limit && !effects.isEmpty() && System.nanoTime()<deadline;i++) {
				Iterator<ThreeInts> it=effects.peek();
				if(!it.hasNext()) {effects.remove();continue;}
				ThreeInts pos=it.next();
				if(!contains(pos) && loaded(w,pos.x,pos.z))
					ChunkAtmosphereManager.proxy.runEffectsOnBlock(w,w.getBlock(pos.x,pos.y,pos.z),pos.x,pos.y,pos.z);
			}
		} catch(Exception e) {
			ready=false; dirty=false; executing=false; queue=null;
			nextVolume=null; nextObserved=null; nextSensitive=null; nextPlants=null;parents=null;traceEnd=null;markers=new com.hbm.inspection.LeakMarker[0];diagnosticStatus="Ошибка расчёта";
			MainRegistry.logger.warn("Section atmosphere scan failed at "+getRootPosition(),e);
		}
		return !disposed && (isCalculating() || !effects.isEmpty());
	}
	@Override public void run() { request(); }
