package com.hbm.handler.atmosphere;

import java.util.BitSet;
import java.util.HashMap;
import java.util.Map;
import java.util.Iterator;
import java.util.NoSuchElementException;

/** Sparse 16x16x16 section masks; no node or adjacency set per block. */
final class SectionMask implements Iterable<int[]> {
    private final Map<Long,BitSet> sections = new HashMap<>();
    private long cachedKey = Long.MIN_VALUE;
    private BitSet cached;
    private long count;
    private static long key(int x,int y,int z) {
        return ((long)(x >> 4) & 0x3ffffffL) << 30
            | ((long)(z >> 4) & 0x3ffffffL) << 4 | (y >> 4);
    }
    private static int index(int x,int y,int z) {
        return (y & 15) << 8 | (z & 15) << 4 | (x & 15);
    }
    private BitSet section(long k,boolean create) {
        if(k != cachedKey) { cachedKey=k; cached=sections.get(k); }
        if(cached==null && create) { cached=new BitSet(4096); sections.put(k,cached); }
        return cached;
    }
    boolean add(int x,int y,int z) {
        if(y<0 || y>=256) return false;
        BitSet bits=section(key(x,y,z),true); int i=index(x,y,z);
        if(bits.get(i)) return false;
        bits.set(i); count++; return true;
    }
    boolean contains(int x,int y,int z) {
        if(y<0 || y>=256) return false;
        BitSet bits=sections.get(key(x,y,z));
        return bits!=null && bits.get(index(x,y,z));
    }
    boolean touchesChunk(int cx,int cz) {
        for(int y=0;y<256;y+=16) if(sections.containsKey(key(cx<<4,y,cz<<4))) return true;
        return false;
    }
    int size() {return (int)Math.min(Integer.MAX_VALUE,count);}
    long longSize(){return count;}
    private static int signed26(long n) {return ((int)n << 6) >> 6;}
    public Iterator<int[]> iterator() {
        return new Iterator<int[]>() {
            final Iterator<Map.Entry<Long,BitSet>> it=sections.entrySet().iterator();
            Map.Entry<Long,BitSet> e;
            int bit=-1;
            public boolean hasNext() {
                if(e!=null && bit>=0) return true;
                while(it.hasNext()) { e=it.next(); bit=e.getValue().nextSetBit(0); if(bit>=0)return true; }
                return false;
            }
            public int[] next() {
                if(!hasNext()) throw new NoSuchElementException();
                long k=e.getKey(); int b=bit;
                bit=e.getValue().nextSetBit(b+1);
                return new int[]{(signed26(k>>30)<<4)+(b&15), ((int)(k&15)<<4)+(b>>8), (signed26(k>>4)<<4)+((b>>4)&15)};
            }
        };
    }
}
