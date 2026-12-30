#include "codec.hpp"
#include <sstream>
#include <set>
namespace lc {
static constexpr U now=1850000000;
static constexpr int cars=100,sets=10;
static constexpr array<int,6> sizes{1,20,40,60,80,100};
static constexpr array<int,6> pattern{0,1,5,2,4,3};
static string tag(const Token& a){
    ostringstream s;s<<hex<<setfill('0');
    for(auto v:a)s<<setw(2)<<unsigned(v);
    return s.str();
}
static void study(bool full,int group,const string& dir){
    ensure(group>=1&&group<=3,"group 1, 2 or 3");
    ensure(!dir.empty()&&filesystem::create_directory(dir),"choose a new output directory");
    Params p(full);Random rng;
    cout<<"Group "<<group<<" | 100 cars | ten 64-byte reports per car | new system and keys"<<endl;
    p.describe();
    auto setup=csv(dir,"setup","group,profile,n,m,q,k,s_key,s_sign,g,round_sd,norm_scale,window_s,setup_ms,public_matrix_sha256,public_keys_sha256");
    auto keylog=csv(dir,"keys","group,car,vehicle_prep_ms,ta_issue_ms,vehicle_check_ms,valid");
    auto slog=csv(dir,"single","group,car,set,bytes,sign_ms,trials,verify_ms,valid");
    auto ident=csv(dir,"sets","group,set,count,public_commitments_sha256");
    auto pairs=csv(dir,"pairs","group,set,round,block_position,position,count,order,first_car,sequential_ms,aggregate_ms,batch_verify_ms,total_ms,valid");
    auto wire=csv(dir,"wire","group,set,round,position,format,count,individual_bytes,bundle_bytes,encode_ms,decode_ms,verify_ms,identical_fields,valid");
    auto t0=Clock::now();Authority ta(p,rng);double init=ms(t0);const auto& A=ta.trap.A;
    ensure(ta.trap.checkTrap(),"trapdoor check");
    cout<<fixed<<setprecision(3)<<"[PASS] system initialized "<<init<<" ms"<<endl;
    array<vector<Signed>,sets> pool;
    for(auto& v:pool)v.reserve(cars);
    Bytes pubtags;
    for(int car=1;car<=cars;++car){
        auto account=ta.enroll(rng,car,sets);Timings cost{};
        auto key=keygen(rng,ta,account,1,now,cost);
        keylog<<group<<','<<car<<','<<cost.vehicle<<','<<cost.issue<<','<<cost.check<<",1"<<endl;
        raw(pubtags,digest(16,{octets(key.pub->X),octets(key.pub->U2)}));
        if(car==1){
            for(U j=1;j<=5;++j){
                auto warm=sign(p,A,rng,key,traffic(car,4000+j),now);
                ensure(verify(p,A,warm,now),"warm sign");
            }
        }
        for(int si=0;si<sets;++si){
            auto msg=traffic(car,si+1);ensure(msg.size()==64,"test message length");
            auto t=Clock::now();auto sig=sign(p,A,rng,key,msg,now);double s=ms(t);
            t=Clock::now();bool ok=verify(p,A,sig,now);double v=ms(t);
            ensure(ok && sig.item.message==msg && sig.item.pk==key.pub,"single verification");
            slog<<group<<','<<car<<','<<si+1<<','<<msg.size()<<','<<s<<','<<sig.trials<<','<<v<<",1\n";
            pool[si].push_back(std::move(sig));
        }
        slog.flush();if(car%10==0)cout<<"[PASS] "<<car<<" keys | "<<car*sets<<" signatures"<<endl;
    }
    setup<<group<<','<<p.name()<<','<<p.n<<','<<p.m<<','<<p.q<<",512,"<<L(p.sk)<<','<<L(p.sy)<<','<<p.g<<','<<p.round_sd<<','<<p.bound<<','<<p.window<<','<<init<<','<<tag(digest(17,{octets(A)}))<<','<<tag(digest(18,{pubtags}))<<endl;
    set<string> seen;
    for(int si=0;si<sets;++si){
        Bytes data;
        for(int k=0;k<cars;++k){
            auto& item=pool[si][k].item;
            ensure(item.message==traffic(k+1,si+1),"set assignment");raw(data,octets(item.w));
        }
        auto id=tag(digest(19,{data}));ensure(seen.insert(id).second,"set must be distinct");
        ident<<group<<','<<si+1<<','<<cars<<','<<id<<endl;
    }
    for(int n:sizes){
        span<const Signed> batch(pool[0].data(),n);
        (void)paired(p,A,batch,now,true);(void)paired(p,A,batch,now,false);
    }
    int nmeas=0;array<int,sets> prev{};
    for(int round=0;round<12;++round){
        const int rotation=round%6, half=round/6;
        for(int j=0;j<sets;++j){
            int si=(j+3*rotation+3*(group-1))%sets;
            int first=(rotation*17+si*7+(group-1)*31)%cars;
            auto& v=pool[si];
            rotate(v.begin(),v.begin()+((first-prev[si]+cars)%cars),v.end());prev[si]=first;
            ensure(v.front().item.message==traffic(first+1,si+1),"wrong rotation");
            for(int slot=0;slot<6;++slot){
                int n=sizes[(pattern[slot]+rotation+si+group-1)%6];
                bool seqfirst=(si+slot+half+group-1)%2==0;
                auto result=paired(p,A,span<const Signed>(v.data(),n),now,seqfirst);
                pairs<<group<<','<<si+1<<','<<round+1<<','<<j+1<<','<<slot+1<<','<<n<<','<<(seqfirst?"S-A":"A-S")<<','<<first+1<<','
                     <<result.seq<<','<<result.agg<<','<<result.ver<<','<<result.agg+result.ver<<",1\n";
                ++nmeas;
            }
            pairs.flush();
        }
        cout<<"[PASS] round "<<round+1<<": "<<nmeas<<" pairs"<<endl;
    }
    ensure(nmeas==720,"count");
    // The codec control is a separate phase, outside all paired timing regions.
    int nw=0;
    for(int si=0;si<sets;++si){
        auto& v=pool[si];
        rotate(v.begin(),v.begin()+((cars-prev[si])%cars),v.end());
        size_t ind=0;
        for(auto& s:v)ind+=encode(p,s).size();
        auto b=aggregate(p,v,now);ensure(b.items.size()==cars && b.excluded==0,"wire bundle");
        if(si==0){
            (void)timeFrame(p,A,b,false);(void)timeFrame(p,A,b,true);
        }
        for(int r=0;r<2;r++){
            for(int pos=0;pos<2;pos++){
                bool one=(group-1+si+r+pos)%2==1;
                WireTime st=timeFrame(p,A,b,one);
                size_t expected=ind-size_t(cars-1)*(12+size_t(p.m)*8)-(one?size_t(cars)*p.n*p.n*4:0);
                ensure(st.length==expected,"wire size");
                wire<<group<<','<<si+1<<','<<r+1<<','<<pos+1<<','<<(one?"X":"XU")<<','<<cars<<','<<ind<<','<<st.length<<','<<st.encoding<<','<<st.decoding<<','<<st.verifying<<",1,1"<<endl;
                ++nw;
            }
        }
        cout<<"[PASS] wire "<<si+1<<"/10: both formats, both orders"<<endl;
    }
    ensure(nw==40,"frame count");cout<<"RESULT: 100 keys | 1000 signatures | 720 timed pairs | 40 frames | ALL PASS"<<endl;
}
}
int main(int argc,char** argv){
    try{
        if(argc!=4 || (std::string(argv[1])!="full" && std::string(argv[1])!="small"))
            throw std::runtime_error("Usage: ./study small|full GROUP NEW_DIRECTORY");
        lc::study(std::string(argv[1])=="full",std::stoi(argv[2]),argv[3]);
    }catch(const std::exception& e){std::cerr<<"ERROR: "<<e.what()<<std::endl;return 1;}
}
