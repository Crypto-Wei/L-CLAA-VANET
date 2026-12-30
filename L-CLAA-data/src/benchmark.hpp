#pragma once
#include "wire.hpp"
#include <filesystem>
#include <fstream>
namespace lc {
inline ofstream csv(const string& dir,const string& file,const string& header){
    ofstream out(dir+"/"+file+".csv");out.exceptions(ios::badbit|ios::failbit);
    out<<header<<'\n'<<fixed<<setprecision(9);return out;
}
struct BatchTime { double seq=0,agg=0,ver=0; };
inline BatchTime paired(const Params& p,const vector<U>& A,span<const Signed> batch,U now,bool seqFirst){
    BatchTime times;
    auto sequential=[&](){
        auto t=Clock::now();size_t valid=0;
        for(auto& entry:batch)valid+=verify(p,A,entry,now);
        times.seq=ms(t);ensure(valid==batch.size(),"batch sequential verification");
    };
    auto aggregated=[&](){
        auto t=Clock::now();auto b=aggregate(p,batch,now);times.agg=ms(t);
        t=Clock::now();bool ok=verifyBatch(p,A,b);times.ver=ms(t);
        ensure(ok&&b.excluded==0&&b.items.size()==batch.size(),"aggregate check");
    };
    if(seqFirst){sequential();aggregated();}else{aggregated();sequential();}
    return times;
}
inline void benchmark(Params p,const string& dir){
    ensure(!dir.empty(),"provide a new destination directory");
    ensure(!filesystem::exists(dir+"/single.csv"),"choose a new directory to protect previous results");
    filesystem::create_directories(dir);
    auto setup=csv(dir,"setup","n,m,q,k,sk,sy,norm_scale,window_s,setup_ms");
    auto users=csv(dir,"keys","car,vehicle_prep_ms,ta_issue_ms,vehicle_check_ms,valid");
    auto single=csv(dir,"single","car,seq,pid_ms,sign_ms,trials,verify_ms,valid");
    auto pairedLog=csv(dir,"batch","count,rep,order,first_car,sequential_ms,aggregate_ms,batch_verify_ms,total_ms,valid");
    auto wire=csv(dir,"wire","count,individual_bytes,bundle_bytes,decoded_valid");
    const int count=100,per=10,reps=30;
    const array<int,6> sizes{1,20,40,60,80,100};
    const U ts=1850000000;Random rng;
    cout<<"L-CLAA  |  CPU timings  |  64-byte payloads  |  virtual clock"<<endl;p.describe();
    auto t0=Clock::now();Authority ta(p,rng);double setupMs=ms(t0);
    setup<<p.n<<','<<p.m<<','<<p.q<<",512,"<<L(p.sk)<<','<<L(p.sy)<<','<<p.bound<<','<<p.window<<','<<setupMs<<endl;
    const auto& A=ta.trap.A;
    ensure(ta.trap.checkTrap(),"trapdoor test");
    cout<<fixed<<setprecision(3)<<"[PASS] Setup and trapdoor check. Setup "<<setupMs<<" ms"<<endl;
    vector<Signed> pool;pool.reserve(2*count);
    double tSign=0,tVerify=0,tIssue=0;int attempts=0;
    for(U car=1;car<=count;car++){
        auto account=ta.enroll(rng,car,per);
        Timings tc;auto key=keygen(rng,ta,account,1,ts,tc);
        users<<car<<','<<tc.vehicle<<','<<tc.issue<<','<<tc.check<<",1"<<endl;tIssue+=tc.issue;
        if(car==1){
            for(U j=1;j<=5;j++){
                auto warm=sign(p,A,rng,key,traffic(car,4000+j),ts);
                ensure(verify(p,A,warm,ts),"warm-up");
            }
        }
        for(U sequence=1;sequence<=per;sequence++){
            auto t=Clock::now();auto pid=pseudonym(account.real,account.seed,sequence);
            double tp=ms(t);ensure(ta.trace(pid)==account.real,"trace");
            auto bytes=traffic(car,sequence);
            t=Clock::now();auto entry=sign(p,A,rng,key,bytes,ts);double a=ms(t);
            t=Clock::now();bool ok=verify(p,A,entry,ts);double v=ms(t);
            ensure(ok,"single acceptance");tSign+=a;tVerify+=v;attempts+=entry.trials;
            single<<car<<','<<sequence<<','<<tp<<','<<a<<','<<entry.trials<<','<<v<<",1\n";
            if(sequence==1)pool.push_back(std::move(entry));
        }
        single.flush();
        if(car%10==0)cout<<"[PASS] "<<car<<" keys, "<<car*per<<" individual signatures"<<endl;
    }
    cout<<"Mean issue "<<tIssue/count<<" ms | sign "<<tSign/(count*per)
        <<" ms | verify "<<tVerify/(count*per)<<" ms | trials "<<double(attempts)/(count*per)<<endl;
    // Duplicate descriptors to take circular slices without copying keys in timed regions.
    for(int i=0;i<count;i++)pool.push_back(pool[i]);
    for(int sz:sizes){
        span<const Signed> batch(pool.data(),sz);
        auto b=aggregate(p,batch,ts);
        size_t sc=0;for(auto& entry:batch)sc+=encode(p,entry).size();
        auto bytes=encode(p,b);
        auto received=decode(p,bytes);
        ensure(verifyBatch(p,A,received)&&received.items.size()==size_t(sz),"wire verification");
        wire<<sz<<','<<sc<<','<<bytes.size()<<",1"<<endl;
        (void)paired(p,A,batch,ts,true);(void)paired(p,A,batch,ts,false);
    }
    cout<<"[PASS] 6 encoded batches decoded and verified"<<endl;
    array<double,6> seq{},end{};
    for(int rep=0;rep<reps;rep++){
        for(int j=0;j<6;j++){
            int i=(j+rep)%6,sz=sizes[i],start=(rep*17)%count;
            bool first=(rep%2==0);
            auto result=paired(p,A,span<const Signed>(pool.data()+start,sz),ts,first);
            double total=result.agg+result.ver;
            seq[i]+=result.seq;end[i]+=total;
            pairedLog<<sz<<','<<rep+1<<','<<(first?"S-A":"A-S")<<','<<start+1<<','
              <<result.seq<<','<<result.agg<<','<<result.ver<<','<<total<<",1"<<endl;
        }
    }
    cout<<" count    sequential ms    aggregate + verify ms    speedup"<<endl;
    for(int i=0;i<6;i++)
        cout<<setw(6)<<sizes[i]<<setw(17)<<seq[i]/reps<<setw(25)<<end[i]/reps
            <<setw(11)<<seq[i]/end[i]<<"x"<<endl;
    cout<<"RESULT: 100 keys | 1000 signatures | 180 paired runs | ALL PASS"<<endl;
}
}
