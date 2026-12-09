package com.hbm.handler.atmosphere;
import java.util.HashSet;
import java.util.Random;
public final class SectionMaskTest {
    public static void main(String[] args) {
        SectionMask m=new SectionMask();
        HashSet<String> reference=new HashSet<>();
        Random r=new Random(5853);
        for(int i=0;i<100000;i++) {
            int x=r.nextInt(1025)-512,y=r.nextInt(256),z=r.nextInt(1025)-512;
            String k=x+","+y+","+z;
            if(m.add(x,y,z)!=reference.add(k) || !m.contains(x,y,z) || m.add(x,y,z))throw new AssertionError(k);
        }
        if(m.size()!=reference.size() || m.contains(0,-1,0) || m.add(0,256,0))throw new AssertionError();
        for(int[] p:m)if(!reference.remove(p[0]+","+p[1]+","+p[2]))throw new AssertionError("iteration");
        if(!reference.isEmpty())throw new AssertionError("missing");
        SectionMask solid=new SectionMask();
        for(int x=-16;x<16;x++)for(int y=0;y<32;y++)for(int z=-16;z<16;z++)solid.add(x,y,z);
        if(solid.size()!=32768 || !solid.touchesChunk(-1,-1) || solid.touchesChunk(2,2))throw new AssertionError("section boundaries");
        System.out.println("SectionMask tests passed");
    }
}
