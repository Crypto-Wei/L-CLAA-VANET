#pragma once
#include "benchmark.hpp"
namespace lc {
// A second local frame uses exactly the original field widths. Its distinct magic
// marks U as derived at the receiver; the original v1.0.0 reader is unchanged.
inline Bytes encodeXFrame(const Params& p, const Bundle& b) {
    ensure(!b.items.empty() && b.items.size()<=100 && b.sum.size()==size_t(p.m),"shape X");
    Bytes out;
    out.reserve(12+b.items.size()*(4*p.n*p.n+4*p.n+136)+8*p.m);
    add32(out,0x3158434c);add32(out,U(p.n));add32(out,U(b.items.size()));
    for (const auto& it: b.items) {
        ensure(itemOK(p,it),"item X");
        raw(out,it.pk->pid); raw(out,octets(it.pk->X));
        add32(out,it.ts); add32(out,U(it.message.size()));
        raw(out,it.message);raw(out,octets(it.w));
    }
    raw(out,octets(b.sum));return out;
}
inline Bundle decodeXFrame(const Params& p,span<const B> bytes) {
    Reader r{bytes};
    ensure(r.u32()==0x3158434c && r.u32()==U(p.n),"X frame version");
    U n=r.u32();ensure(n>0 && n<=100,"X count");
    Bundle b;
    for(U i=0;i<n;++i) {
        Public pk; r.read(pk.pid.data(),64);
        pk.X=r.residues(p.n*p.n,p.mask);
        pk.U2=bindU(p,pk.pid,pk.X);
        U ts=r.u32(), len=r.u32();ensure(len>0 && len<=4096,"message length");
        Bytes msg(len);r.read(msg.data(),len);
        b.items.push_back({make_shared<const Public>(std::move(pk)),std::move(msg),ts,r.residues(p.n,p.mask)});
    }
    b.sum.resize(p.m);r.read(b.sum.data(),p.m*8);ensure(r.remain.empty(),"frame length");
    return b;
}
inline void equalFields(const Bundle& a,const Bundle& b){
    ensure(a.items.size()==b.items.size() && a.sum==b.sum,"count or response");
    for(size_t i=0;i<a.items.size();++i){
        const auto& x=a.items[i];const auto& y=b.items[i];
        ensure(x.pk->pid==y.pk->pid && x.pk->X==y.pk->X && x.pk->U2==y.pk->U2 &&
               x.ts==y.ts && x.message==y.message && x.w==y.w,"decoded fields");
    }
}
struct WireTime {size_t length; double encoding,decoding,verifying;};
inline WireTime timeFrame(const Params& p,const vector<U>& A,const Bundle& b,bool one){
    auto t=Clock::now();auto data=one?encodeXFrame(p,b):encode(p,b);double enc=ms(t);
    t=Clock::now();auto rec=one?decodeXFrame(p,data):decode(p,data);double dec=ms(t);
    t=Clock::now();bool ok=verifyBatch(p,A,rec);double ver=ms(t);
    ensure(ok,"received frame verification");equalFields(b,rec);
    return {data.size(),enc,dec,ver};
}
}
