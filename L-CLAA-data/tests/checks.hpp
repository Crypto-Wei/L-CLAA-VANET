#pragma once
#include "wire.hpp"
#include "oracle.hpp"
#include <fstream>
#include <filesystem>
namespace lc {
inline void saveFile(const string& path,span<const B> bytes){
    ofstream f(path,ios::binary);f.write((const char*)bytes.data(),bytes.size());ensure(f.good(),"write test data");
}
inline void test(Params p,const string& fixture=""){
    Random rng;constexpr U ts=1850000000;int pass=0;
    auto ok=[&](bool condition,const string& label){
        ensure(condition,label); ++pass; cout<<"[PASS] "<<label<<endl;
    };
    cout<<"L-CLAA  |  functional checks  |  simulated UTC clock"<<endl;p.describe();
    Authority ta(p,rng);const auto& A=ta.trap.A;
    ok(ta.trap.checkTrap(),"01  TA: trapdoor relation A[R;I] = G");
    auto alice=ta.enroll(rng,1), bob=ta.enroll(rng,2);
    const auto a1=pseudonym(alice.real,alice.seed,1);
    const auto a2=pseudonym(alice.real,alice.seed,2);
    const auto b1=pseudonym(bob.real,bob.seed,1);
    ok(a1!=a2&&a1!=b1&&a2!=b1 && a1==pseudonym(alice.real,alice.seed,1),
       "02  two vehicles, three distinct reproducible pseudonyms");
    ok(ta.trace(a1)==alice.real && ta.trace(a2)==alice.real && ta.trace(b1)==bob.real,
       "03  TA trace: both aliases resolve to the registered owner");
    Timings t;Keys k=keygen(rng,ta,alice,1,ts,t);
    const auto& pub=*k.pub;
    Request req{a1,pub.X,ts,auth(p,alice.credential,a1,pub.X,ts)};
    ok(ta.authorize(req,ts),"04  valid key request accepted");
    req.proof^=2;ok(!ta.authorize(req,ts),"05  invalid key request rejected");
    req.proof^=2;ok(!ta.authorize(req,ts+6),"06  stale key request rejected");
    ok(mm(p,A,k.s1)==pub.X && checkKey(p,A,pub,k.s2),"07  X = A S1 and A S2 = H2(PID,X)");
    k.s2[0]+=1;ok(!checkKey(p,A,pub,k.s2),"08  modified partial key rejected");k.s2[0]-=1;
    auto ka=keygen(rng,ta,alice,2,ts,t), kb=keygen(rng,ta,bob,1,ts,t);
    vector<Signed> list{
        sign(p,A,rng,k,traffic(1,1),ts),sign(p,A,rng,kb,traffic(2,2),ts),
        sign(p,A,rng,ka,traffic(1,3),ts)};
    ok(all_of(list.begin(),list.end(),[&](auto& s){return verify(p,A,s,ts);}),
       "09  all three valid signatures accepted (Eq. 6)");
    Signed bad=list.front();bad.item.message[1]^=1;
    ok(!verify(p,A,bad,ts),"10  changed message rejected");
    bad=list[0];bad.item.w[0]^=1;
    ok(!verify(p,A,bad,ts),"11  changed signature w rejected");
    bad=list[0];bad.z[0]+=1;ok(!verify(p,A,bad,ts),"12  changed signature z rejected");
    bad=list[0];bad.item.pk=kb.pub;ok(!verify(p,A,bad,ts),"13  wrong public key rejected");
    ok(verify(p,A,list[0],ts+5)&&!verify(p,A,list[0],ts+6)&&!verify(p,A,list[0],ts-1),
       "14  freshness: age 5 accepted, age 6 and future rejected");
    bad=list[0];bad.z[0]=numeric_limits<L>::max();
    ok(!normOK(p,bad.z)&&!verify(p,A,bad,ts),"15  out-of-range vector rejected");
    auto good=aggregate(p,list,ts);
    ok(good.items.size()==3&&good.excluded==0&&verifyBatch(p,A,good),
       "16  valid three-message aggregate accepted (Eq. 7)");
    auto modified=good;modified.items[1].message[2]^=1;
    ok(!verifyBatch(p,A,modified),"17  changed payload in aggregate rejected");
    modified=good;modified.sum[0]+=1;
    ok(!verifyBatch(p,A,modified),"18  changed aggregate vector rejected");
    auto mixed=list;mixed[1].item.ts-=6;mixed[2]=bad;
    auto filtered=aggregate(p,mixed,ts);
    ok(filtered.excluded==2&&filtered.items.size()==1&&verifyBatch(p,A,filtered),
       "19  RSU discards stale and oversized inputs before aggregation");
    ok(!verifyBatch(p,A,aggregate(p,list,ts+6))&&!verifyBatch(p,A,Bundle{}),
       "20  empty batch rejected");
    auto frame=encode(p,good);auto back=decode(p,frame);
    ok(encode(p,back)==frame&&verifyBatch(p,A,back),"21  binary round trip and re-verification");
    auto single=decode(p,encode(p,list[0]));
    ok(verify(p,A,{single.items.at(0),single.sum,0},ts),"22  single-message wire round trip");
    auto invalid=[&](const Bytes& a){
        try{(void)decode(p,a);}catch(const runtime_error&){return true;}return false;
    };
    auto altered=frame;altered[12+64+4*p.n*p.n]^=1;
    ok(invalid(altered),"23  inconsistent serialized public key rejected");
    altered=frame;altered.pop_back();ok(invalid(altered),"24  truncated frame rejected");
    altered=frame;altered.push_back(1);ok(invalid(altered),"25  trailing bytes rejected");
    if(!fixture.empty()){
        ensure(p.n==8,"publish only small public examples");
        filesystem::create_directories(fixture);
        saveFile(fixture+"/A.bin",octets(A));saveFile(fixture+"/batch.bin",frame);
        for(int i=0;i<3;i++)saveFile(fixture+"/signed"+to_string(i)+".bin",encode(p,list[i]));
    }
#ifdef USE_NTL
    oracle(p,A,k,list,good);
#endif
    cout<<"RESULT: "<<pass<<"/25 passed  |  n="<<p.n<<"  |  NO FAILURES"<<endl;
}
}
