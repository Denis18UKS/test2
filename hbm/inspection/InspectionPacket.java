package com.hbm.inspection;

import cpw.mods.fml.common.network.ByteBufUtils;
import cpw.mods.fml.common.network.simpleimpl.*;
import cpw.mods.fml.relauncher.Side;
import cpw.mods.fml.relauncher.SideOnly;
import io.netty.buffer.ByteBuf;

public final class InspectionPacket implements IMessage {
    public int kind,dimension;
    public boolean active;
    public String status="";
    public LeakMarker[] markers=new LeakMarker[0];
    public InspectionPacket(){}
    public InspectionPacket(int kind,int dimension,boolean active,String status,LeakMarker[] markers) {
        this.kind=kind;this.dimension=dimension;this.active=active;this.status=status;this.markers=markers;
    }
    public void toBytes(ByteBuf b) {
        b.writeByte(kind);b.writeInt(dimension);b.writeBoolean(active);
        ByteBufUtils.writeUTF8String(b,status);
        b.writeByte(markers.length);
        for(LeakMarker m:markers){b.writeInt(m.x);b.writeInt(m.y);b.writeInt(m.z);b.writeByte(m.side);b.writeByte(m.quality);}
    }
    public void fromBytes(ByteBuf b) {
        kind=b.readUnsignedByte();dimension=b.readInt();active=b.readBoolean();
        status=ByteBufUtils.readUTF8String(b);
        int n=b.readUnsignedByte();if(n>8)throw new IllegalArgumentException("Too many markers");
        markers=new LeakMarker[n];
        for(int i=0;i<n;i++){int x=b.readInt(),y=b.readInt(),z=b.readInt(),side=b.readUnsignedByte(),q=b.readUnsignedByte();if(side>5||q>2)throw new IllegalArgumentException("Invalid marker");markers[i]=new LeakMarker(x,y,z,side,q);}
    }
    public static final class Handler implements IMessageHandler<InspectionPacket,IMessage>{
        @Override @SideOnly(Side.CLIENT)
        public IMessage onMessage(InspectionPacket m,MessageContext ctx){InspectionClient.accept(m);return null;}
    }
}
