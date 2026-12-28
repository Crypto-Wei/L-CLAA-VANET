#include "checks.hpp"
#include "benchmark.hpp"
int main(int argc,char** argv){
 try{
    const char* usage="Usage: ./lclaa test small|full [public_fixture_dir]  OR  ./lclaa bench small|full NEW_DIR";
    if(argc<3||argc>4||(std::string(argv[2])!="small"&&std::string(argv[2])!="full"))
       throw std::runtime_error(usage);
    lc::Params p(std::string(argv[2])=="full");std::string mode=argv[1];
    if(mode=="test")lc::test(p,argc>3 ? argv[3]:"");
    else if(mode=="bench"&&argc==4)lc::benchmark(p,argv[3]);
    else throw std::runtime_error(usage);
 }catch(const std::exception& e){
    std::cerr<<"ERROR: "<<e.what()<<std::endl;return 1;
 }
 return 0;
}
