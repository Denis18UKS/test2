package com.hbm.handler.atmosphere;
public final class SectionFrontierTest {
    public static void main(String[] args) {
        SectionFrontier q=new SectionFrontier();
        for(int i=0;i<1100000;i++)q.push(-30000000+i*13, i&255, 30000000-i*11);
        for(int i=0;i<1100000;i++){
            long p=q.pop();
            if(SectionFrontier.x(p)!=-30000000+i*13 || SectionFrontier.y(p)!=(i&255) || SectionFrontier.z(p)!=30000000-i*11)throw new AssertionError("index "+i);
        }
        if(!q.isEmpty())throw new AssertionError();
        q.push(30000000,255,-30000000);
        long p=q.pop();
        if(SectionFrontier.x(p)!=30000000||SectionFrontier.z(p)!=-30000000||SectionFrontier.y(p)!=255)throw new AssertionError();
        for(int i=0;i<20000;i++){
            q.push(i-10000,i&255,-i);
            long v=q.pop();
            if(SectionFrontier.x(v)!=i-10000||SectionFrontier.z(v)!=-i||SectionFrontier.y(v)!=(i&255))throw new AssertionError("interleaved "+i);
        }
        System.out.println("SectionFrontier tests passed (1,100,000 absolute positions and interleaving)");
    }
}
