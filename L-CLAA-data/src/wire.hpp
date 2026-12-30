#pragma once
#include "protocol.hpp"
namespace lc {
// Versioned local wire format, not an IEEE packet. Both X and U are sent.
// 4-byte magic + 4-byte n + 4-byte count, framed items and one signed 64-bit vector.
inline Bytes encode(const Params& p,span<const Item> items,const vector<L>& z){
    ensure(!items.empty()&&items.size()<=100&&z.size()==size_t(p.m),"invalid frame shape");
    Bytes bytes;bytes.reserve(12+items.size()*(8*p.n*p.n+4*p.n+136)+8*p.m);
    add32(bytes,0x3141434c);add32(bytes,p.n);add32(bytes,U(items.size()));
    for(const auto& it:items){
        ensure(itemOK(p,it),"invalid message");
        raw(bytes,it.pk->pid);raw(bytes,octets(it.pk->X));raw(bytes,octets(it.pk->U2));
        add32(bytes,it.ts);add32(bytes,U(it.message.size()));raw(bytes,it.message);raw(bytes,octets(it.w));
    }
    raw(bytes,octets(z));return bytes;
}
inline Bytes encode(const Params& p,const Signed& s){return encode(p,span<const Item>(&s.item,1),s.z);}
inline Bytes encode(const Params& p,const Bundle& b){return encode(p,b.items,b.sum);}
struct Reader{
    span<const B> remain;
    void read(void* ptr,size_t n){
        ensure(remain.size()>=n,"truncated frame");memcpy(ptr,remain.data(),n);remain=remain.subspan(n);
    }
    U u32(){U v;read(&v,4);return v;}
    vector<U> residues(int size,U mask){
        vector<U> v(size);read(v.data(),v.size()*4);
        for(U x:v)ensure(x<=mask,"residue out of range");
        return v;
    }
};
inline Bundle decode(const Params& p,span<const B> bytes){
    Reader r{bytes};ensure(r.u32()==0x3141434c && r.u32()==U(p.n),"incompatible frame");
    auto count=r.u32();ensure(count>0&&count<=100,"bad count");
    Bundle b;
    for(U i=0;i<count;++i){
        Public pk;r.read(pk.pid.data(),64);
        pk.X=r.residues(p.n*p.n,p.mask);pk.U2=r.residues(p.n*p.n,p.mask);
        ensure(pk.U2==bindU(p,pk.pid,pk.X),"public key binding mismatch");
        U ts=r.u32();U len=r.u32();ensure(len>0&&len<=4096,"bad payload size");
        Bytes msg(len);r.read(msg.data(),len);
        b.items.push_back({make_shared<const Public>(std::move(pk)),std::move(msg),ts,r.residues(p.n,p.mask)});
    }
    b.sum.resize(p.m);r.read(b.sum.data(),p.m*8);ensure(r.remain.empty(),"trailing bytes");
    return b;
}
} // namespace lc
