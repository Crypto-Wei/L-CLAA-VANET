#pragma once
// Course experiment only. Not hardened, and not interoperable with a published implementation.
#include <bit>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <numeric>
#include <random>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>
#include <CommonCrypto/CommonDigest.h>
#define ACCELERATE_NEW_LAPACK
#include <Accelerate/Accelerate.h>

namespace lc {
using namespace std;
using U = uint32_t;
using I = int32_t;
using L = int64_t;
using B = uint8_t;
using Bytes = vector<B>;
using Pid = array<B,64>;
using Token = array<B,32>;
using Clock = chrono::steady_clock;
inline double ms(Clock::time_point start) {
  return chrono::duration<double,milli>(Clock::now()-start).count();
}
inline void ensure(bool v,string_view reason) { if (!v) throw runtime_error(string(reason)); }

struct Params {
    int n, bits, w, m; U q, mask;
    double sk, sy;
    static constexpr double g=5.0, round_sd=2.5, bound=1.25;
    static constexpr int window=5;
    explicit Params(bool full): n(full?512:8), bits(full?25:12),
      w(n*bits), m(2*w), q(U(1)<<bits), mask(q-1),
      sk(full?2048:256), sy(ldexp(1.0,full?48:26)) {}
    I center(U x) const { return I((x+q/2)&mask)-I(q/2); }
    string name() const { return n==512?"full":"small"; }
    void describe() const {
        cout<<"profile="<<name()<<"  n="<<n<<"  m="<<m<<"  q=2^"<<bits
            <<"  k=512  s_key="<<int(sk)<<"  s_sign=2^"<<int(log2(sy))<<endl;
    }
};
// OS-generated randomness. A private buffer avoids a system call for each coefficient.
struct Random {
    array<uint64_t,4096> words{}; size_t pos=words.size();
    using result_type=uint64_t;
    static constexpr uint64_t min(){return 0;}
    static constexpr uint64_t max(){return UINT64_MAX;}
    uint64_t operator()(){
        if (pos==words.size()){arc4random_buf(words.data(),sizeof(words));pos=0;}
        return words[pos++];
    }
    double unit(){return (double((*this)()>>12)+0.5)*0x1.0p-52;}
    template<size_t K> array<B,K> octets(){
        array<B,K> out{};arc4random_buf(out.data(),K);return out;
    }
    I ternary(){
        // Consume 2-bit chunks, discarding 11 to make +/-1 and 0 equiprobable.
        for (;;) { if (left==0){pool=(*this)();left=32;}
          I t=I(pool&3);pool>>=2;--left;if(t!=3)return t-1; }
    }
    // Rejection from a uniform integer in [-10s,10s]. No cast of a continuous sample.
    L discrete(L s){
        const L radius=10*s; const uint64_t count=2*radius+1;
        const uint64_t threshold=uint64_t(-count)%count;
        for(;;){
            auto draw=(*this)();if(draw<threshold)continue;
            L k=L(draw%count)-radius;double z=double(k)/s;
            if(unit()<exp(-0.5*z*z)) return k;
        }
    }
private:
    uint64_t pool=0;int left=0;
};
// Use explicit framing and little-endian coefficients everywhere. This is a local format.
inline void add32(Bytes& b,U x){ for(int i=0;i<4;i++)b.push_back(B(x>>(8*i))); }
inline void add64(Bytes& b,uint64_t x){ for(int i=0;i<8;i++)b.push_back(B(x>>(8*i))); }
inline U get32(const B* b){return U(b[0])|(U(b[1])<<8)|(U(b[2])<<16)|(U(b[3])<<24);}
template<class C> void raw(Bytes& out,const C& s){out.insert(out.end(),s.begin(),s.end());}
static_assert(std::endian::native==std::endian::little);
template<class T> span<const B> octets(const vector<T>& z){
    return {reinterpret_cast<const B*>(z.data()),z.size()*sizeof(T)};
}
inline Token digest(B domain,initializer_list<span<const B>> input){
    CC_SHA256_CTX c;CC_SHA256_Init(&c);CC_SHA256_Update(&c,&domain,1);
    for(auto s:input){
        U len=U(s.size());CC_SHA256_Update(&c,&len,4);
        if(len)CC_SHA256_Update(&c,s.data(),len);
    }
    Token t;CC_SHA256_Final(t.data(),&c);return t;
}
inline Pid h0(span<const B> a,span<const B> b={}){
    CC_SHA512_CTX c;CC_SHA512_Init(&c);B domain=0;
    CC_SHA512_Update(&c,&domain,1);
    CC_SHA512_Update(&c,a.data(),CC_LONG(a.size()));
    if(!b.empty())CC_SHA512_Update(&c,b.data(),CC_LONG(b.size()));
    Pid t;CC_SHA512_Final(t.data(),&c);return t;
}
inline Pid pseudonym(const array<B,20>& id,const Token& seed,U index){
    ensure(index!=0,"pseudonym index starts at one");
    array<B,36> product{};uint64_t carry=0;
    for(size_t i=0;i<seed.size();++i){uint64_t v=uint64_t(seed[i])*index+carry;
        product[i]=B(v);carry=v>>8;}
    for(int j=0;j<4;++j)product[32+j]=B(carry>>(8*j));
    auto pad=h0(product);auto pid=h0(id,pad);
    for(int i=0;i<64;i++)pid[i]^=pad[i];
    return pid;
}
inline vector<U> expand(const Token& t,size_t len,U mask){
    vector<U> x(len); array<B,36> in{};copy(t.begin(),t.end(),in.begin());
    for(U c=0;size_t(c)*8<len;c++){
        memcpy(in.data()+32,&c,4);Token block;
        CC_SHA256(in.data(),CC_LONG(in.size()),block.data());
        for(int j=0;j<8&&size_t(c)*8+j<len;j++)x[size_t(c)*8+j]=get32(block.data()+4*j)&mask;
    }
    return x;
}
inline U auth(const Params& p,const Token& password,const Pid& id,const vector<U>& X,U ts){
    auto k=digest(1,{password,id,octets(X),{reinterpret_cast<const B*>(&ts),4}});
    return (get32(k.data())&p.mask)|1u;
}
inline vector<U> bindU(const Params& p,const Pid& id,const vector<U>& X){
    return expand(digest(2,{id,octets(X)}),p.n*p.n,p.mask);
}
inline bool fresh(U timestamp,U now){return timestamp<=now && now-timestamp<=Params::window;}

// Integer dot products use unsigned wrap only. 2^bits divides 2^32 exactly.
template<class T> vector<U> mv(const Params& p,const vector<U>& A,const vector<T>& x){
    const int k=int(x.size());ensure(k>0&&A.size()==size_t(p.n)*k,"matrix-vector shape");
    vector<U> y(p.n);
    for(int r=0;r<p.n;r++){
        U sum=0; const U* row=A.data()+size_t(r)*k;
        for(int j=0;j<k;j++)sum+=row[j]*U(x[j]);
        y[r]=sum&p.mask;
    }
    return y;
}
inline void plusq(const Params& p,vector<U>& a,const vector<U>& b){
    ensure(a.size()==b.size(),"sum shape");
    for(size_t i=0;i<a.size();i++)a[i]=(a[i]+b[i])&p.mask;
}
// For products A*short, split in blocks of 2048. Each integer partial sum stays
// below 2^52 when |short| <= 65535, making the double GEMM exact.
template<class Short> vector<U> mm(const Params& p,const vector<U>& A,const vector<Short>& S){
    ensure(A.size()==size_t(p.n)*p.m && S.size()==A.size(),"matrix shape");
    const int n=p.n,k=p.m,b=min(k,2048);
    vector<U> C(n*n,0);vector<double> a(n*b),s(b*n),c(n*n);
    for(int j=0;j<k;j+=b){
        const int h=min(k-j,b);
        for(int r=0;r<n;r++)for(int i=0;i<h;i++)a[r*h+i]=A[r*k+j+i];
        for(int i=0;i<h*n;i++){
            auto v=S[j*n+i];ensure(abs(int(v))<=65535,"short coefficient bound");s[i]=v;
        }
        cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasNoTrans,n,n,h,1,a.data(),h,
                    s.data(),n,0,c.data(),n);
        for(int i=0;i<n*n;++i)C[i]=(C[i]+U(L(c[i])))&p.mask;
    }
    return C;
}
} // namespace lc
