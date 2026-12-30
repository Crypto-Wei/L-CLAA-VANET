// Re-encode the pre-existing public, small-profile fixture in both local formats.
// This fixture tests interoperability of the two readers, outside the timing loop.
#include "codec.hpp"
#include <iterator>
using namespace lc;
Bytes input(const std::filesystem::path& file){
    std::ifstream f(file, std::ios::binary);
    ensure(f.good(), "missing public fixture");
    return {std::istreambuf_iterator<char>(f),std::istreambuf_iterator<char>()};
}
int main(int argc,char** argv){
    try {
        ensure(argc==2,"Use: ./fixture NEW_FILE.bin from the top-level kit folder");
        std::filesystem::path dest(argv[1]);
        ensure(!std::filesystem::exists(dest),"choose a new file");
        Params p(false);
        Bytes matrix=input("data/example/A.bin");
        Reader r{matrix};
        auto A=r.residues(p.n*p.m,p.mask);
        ensure(r.remain.empty(),"length of A");
        auto both=input("data/example/batch.bin");
        auto b=decode(p,both);
        ensure(verifyBatch(p,A,b),"XU fixture");
        auto one=encodeXFrame(p,b);
        auto restored=decodeXFrame(p,one);
        ensure(verifyBatch(p,A,restored),"X fixture");
        equalFields(b,restored);
        ensure(encode(p,restored)==both,"round trip of all fields");
        ensure(both.size()==one.size()+b.items.size()*p.n*p.n*4,"size difference");
        std::ofstream f(dest,std::ios::binary);
        f.exceptions(std::ios::failbit|std::ios::badbit);
        f.write(reinterpret_cast<const char*>(one.data()),one.size());
        f.close();
        std::cout<<"PASS small fixture | XU "<<both.size()<<" | X "<<one.size()
                 <<" | "<<b.items.size()<<" messages | both valid | all fields equal\n";
    }catch(const std::exception& e){
        std::cerr<<e.what()<<'\n';return 1;
    }
}
