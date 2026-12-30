#pragma once
#include "trapdoor.hpp"
#include <map>
namespace lc {
using Identity=array<B,20>;
struct Account { Identity real; Token credential,seed; };
struct Public { Pid pid; vector<U> X,U2; };
using PublicPtr=shared_ptr<const Public>;
struct Keys {PublicPtr pub;vector<int8_t> s1; vector<I> s2;};
struct Request {Pid pid; vector<U> X; U ts, proof;};
struct Item {PublicPtr pk;Bytes message;U ts;vector<U> w;};
struct Signed {Item item; vector<L> z; int trials;};
struct Bundle {vector<Item> items;vector<L> sum;size_t excluded=0;};

struct Authority {
    Trapdoor trap;
    map<Pid,Account> issued;
    explicit Authority(Params p,Random& rng):trap(p,rng){}
    // Secure enrollment and private delivery are represented by function calls.
    Account enroll(Random& rng,U car,U count=4){
        Account a{};string label="CAR-"+to_string(car);
        copy(label.begin(),label.end(),a.real.begin());
        a.seed=rng.octets<32>();a.credential=rng.octets<32>();
        for(U j=1;j<=count;j++){
            auto id=pseudonym(a.real,a.seed,j);
            ensure(issued.emplace(id,a).second,"duplicate PID");
        }
        return a;
    }
    Identity trace(const Pid& pid) const {return issued.at(pid).real;}
    bool authorize(const Request& req,U now) const {
        const Params& p=trap.p;
        auto it=issued.find(req.pid);
        return it!=issued.end() && fresh(req.ts,now) && req.X.size()==size_t(p.n*p.n) &&
               req.proof==auth(p,it->second.credential,req.pid,req.X,req.ts);
    }
    vector<I> issue(Random& rng,const Request& req,U now) const {
        ensure(authorize(req,now),"TA rejected request");
        const auto target=bindU(trap.p,req.pid,req.X);
        return trap.sampleD(rng,target);
    }
};
inline bool checkKey(const Params& p,const vector<U>& A,const Public& pk,const vector<I>& s2){
    return mm(p,A,s2)==pk.U2 && pk.U2==bindU(p,pk.pid,pk.X);
}
struct Timings{double vehicle=0,issue=0,check=0;};
inline Keys keygen(Random& rng,const Authority& ta,const Account& car,U j,U ts,Timings& cost){
    const auto& p=ta.trap.p;const auto& A=ta.trap.A;
    auto t=Clock::now();
    const auto pid=pseudonym(car.real,car.seed,j);
    vector<int8_t> s1(p.m*p.n);
    for(auto& v:s1)v=int8_t(rng.ternary());
    Request req{pid,mm(p,A,s1),ts,0};
    req.proof=auth(p,car.credential,pid,req.X,ts);cost.vehicle=ms(t);
    t=Clock::now();auto s2=ta.issue(rng,req,ts);cost.issue=ms(t);
    t=Clock::now();auto target=bindU(p,pid,req.X);
    ensure(mm(p,A,s2)==target,"partial secret does not match U");
    auto pk=make_shared<const Public>(Public{pid,std::move(req.X),std::move(target)});
    cost.check=ms(t);
    return {std::move(pk),std::move(s1),std::move(s2)};
}
inline pair<vector<U>,vector<U>> challenges(const Params& p,const Item& it){
    auto& pk=*it.pk;
    auto seed3=digest(3,{pk.pid,octets(it.w),it.message});
    auto seed4=digest(4,{pk.pid,octets(pk.X),octets(it.w),it.message,
                         {reinterpret_cast<const B*>(&it.ts),4}});
    return {expand(seed3,p.n,p.mask),expand(seed4,p.n,p.mask)};
}
inline bool normOK(const Params& p,const vector<L>& z){
    if(z.size()!=size_t(p.m))return false;
    double sum=0; for(L a:z)sum+=double(a)*double(a);
    const double bound=p.bound*p.sy;
    return sum<=bound*bound*p.m;
}
inline Signed sign(const Params& p,const vector<U>& A,Random& rng,const Keys& keys,
                   const Bytes& msg,U ts){
    ensure(keys.pub&&keys.s1.size()==size_t(p.n)*p.m&&keys.s2.size()==keys.s1.size(),"secret shape");
    Item it{keys.pub,msg,ts,{}};vector<L> y(p.m),z(p.m);
    for(int attempt=1;attempt<=4096;attempt++){
        for(auto& v:y)v=rng.discrete(L(p.sy));
        it.w=mv(p,A,y);
        auto [u,v]=challenges(p,it);
        vector<I> h3(p.n),h4(p.n);
        for(int j=0;j<p.n;j++){h3[j]=p.center(u[j]);h4[j]=p.center(v[j]);}
        double numer=0.;
        for(int r=0;r<p.m;r++){
            L c=0;auto off=r*p.n;
            for(int j=0;j<p.n;j++)
                c+=L(keys.s1[off+j])*h3[j]+L(keys.s2[off+j])*h4[j];
            z[r]=y[r]+c;
            // ||z||^2 - ||y||^2, expanded to avoid subtracting large close norms.
            numer+=double(c)*(2.0*double(y[r])+double(c));
        }
        // log M = 1. A rejected trial starts over with a fresh y and w.
        double logratio=-1.0-numer/(2.0*p.sy*p.sy);
        if(log(rng.unit())<=min(0.0,logratio)&&normOK(p,z))
            return {std::move(it),std::move(z),attempt};
    }
    throw runtime_error("sampling budget exhausted");
}
inline bool itemOK(const Params& p,const Item& it){
    return it.pk && it.pk->X.size()==size_t(p.n*p.n)&&it.pk->U2.size()==size_t(p.n*p.n)
         &&it.w.size()==size_t(p.n)&&!it.message.empty()&&it.message.size()<=4096;
}
inline vector<U> rhs(const Params& p,const Item& it){
    auto [h3,h4]=challenges(p,it);
    vector<U> y=it.w;plusq(p,y,mv(p,it.pk->X,h3));plusq(p,y,mv(p,it.pk->U2,h4));return y;
}
inline bool verify(const Params& p,const vector<U>& A,const Signed& s,U now){
    if(!itemOK(p,s.item)||!fresh(s.item.ts,now)||!normOK(p,s.z))return false;
    return mv(p,A,s.z)==rhs(p,s.item);
}
inline Bundle aggregate(const Params& p,span<const Signed> input,U now){
    ensure(input.size()<=100,"batch limit");
    Bundle b; b.sum.assign(p.m,0);b.items.reserve(input.size());
    for(const auto& s:input){
        if(!itemOK(p,s.item)||!fresh(s.item.ts,now)||!normOK(p,s.z)){++b.excluded;continue;}
        for(int j=0;j<p.m;j++){
            L tmp=0;ensure(!__builtin_add_overflow(b.sum[j],s.z[j],&tmp),"aggregate overflow");b.sum[j]=tmp;
        }
        b.items.push_back(s.item);
    }
    return b;
}
inline bool verifyBatch(const Params& p,const vector<U>& A,const Bundle& b){
    if(b.items.empty()||b.items.size()>100||b.sum.size()!=size_t(p.m))return false;
    vector<U> right(p.n,0);
    for(const auto& item:b.items){
        if(!itemOK(p,item))return false;
        plusq(p,right,rhs(p,item));
    }
    return mv(p,A,b.sum)==right;
}
inline Bytes traffic(U vehicle,U seq){
    string t="VANET|event=brake|lane="+to_string(vehicle%3+1)+"|speed="+
       to_string(30+(vehicle+seq)%60)+"|seq="+to_string(seq);
    Bytes b(t.begin(),t.end());b.resize(64,32);return b;
}
} // namespace lc
