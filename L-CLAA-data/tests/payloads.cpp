// Exhaust the same traffic(car,seq) calls as the full study. Export public text only.
#include "protocol.hpp"
#include <set>
using namespace lc;
int main(){
    try{
        std::set<Bytes> all;
        std::cout<<"car,set,payload_hex\n";
        for(U j=1;j<=10;++j){
            std::set<Bytes> unique;
            for(U car=1;car<=100;++car){
                auto msg=traffic(car,j);
                ensure(msg.size()==64,"payload size");
                all.insert(msg);unique.insert(msg);
                std::cout<<std::dec<<car<<","<<j<<","<<std::hex<<std::setfill('0');
                for(auto x:msg) std::cout<<std::setw(2)<<unsigned(x);
                std::cout<<"\n";
            }
            ensure(unique.size()==60,"distinct messages per set");
            std::cerr<<"Sequence "<<j<<" | "<<unique.size()<<" different payloads\n";
        }
        ensure(all.size()==600,"distinct messages");
        std::cerr<<"PASS | 1,000 positions | "<<all.size()<<" different 64-byte payloads\n";
        return 0;
    }catch(const std::exception& e){
        std::cerr<<e.what()<<'\n';return 1;
    }
}
