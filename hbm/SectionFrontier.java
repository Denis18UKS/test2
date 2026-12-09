package com.hbm.handler.atmosphere;
import java.util.ArrayDeque;
/** Chunked primitive queue: no relative-coordinate wraparound or fixed frontier capacity. */
final class SectionFrontier {
    private static final int PAGE=4096;
    private final ArrayDeque<long[]> pages=new ArrayDeque<>();
    private int head,tail;
    private long size;
    static long pack(int x,int y,int z){return ((long)x&0x3ffffffL)<<34 | ((long)z&0x3ffffffL)<<8 | (y&255);}
    static int x(long p){return ((int)(p>>>34)<<6)>>6;}
    static int z(long p){return (int)(p<<30>>38);}
    static int y(long p){return (int)p&255;}
    boolean isEmpty(){return size==0;}
    void push(int x,int y,int z){
        if(pages.isEmpty()||tail==PAGE){pages.addLast(new long[PAGE]);tail=0;}
        pages.peekLast()[tail++]=pack(x,y,z);size++;
    }
    long pop(){
        if(size==0)throw new java.util.NoSuchElementException();
        long p=pages.peekFirst()[head++];size--;
        if(size==0){pages.clear();head=tail=0;}
        else if(head==PAGE){pages.removeFirst();head=0;}
        return p;
    }
}
