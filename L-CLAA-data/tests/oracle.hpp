#pragma once
#ifdef USE_NTL
#include <NTL/ZZ.h>
#include <NTL/version.h>
#include <gmp.h>
namespace lc {
// A second arithmetic path. Accumulate exact integers in NTL::ZZ (GMP backend)
// then reduce once at the end. No Accelerate or 32-bit modular kernels here.
template<class T> U exactRow(const Params& p,const vector<U>& M,int row,
                             const vector<T>& x,int stride=1,int j=0){
    static_assert(sizeof(long)==8);
    int cols=int(x.size())/stride;NTL::ZZ acc(0),a;
    for(int i=0;i<cols;i++){
        NTL::conv(a,long(M[row*cols+i]));
        acc+=a*long(x[i*stride+j]);
    }
    return U(NTL::rem(acc,long(p.q)));
}
inline void oracle(const Params& p,const vector<U>& A,const Keys& key,
                   const vector<Signed>& list,const Bundle& b){
    const int lanes=p.n==8?p.n:8;
    cout<<"NTL "<<NTL_VERSION<<" / GMP "<<gmp_version<<": exact integer reference"<<endl;
    for(int i=0;i<lanes;i++)for(int j=0;j<lanes;j++){
        int r=i*(p.n-1)/(lanes-1),c=j*(p.n-1)/(lanes-1);
        ensure(exactRow(p,A,r,key.s1,p.n,c)==key.pub->X[r*p.n+c],"reference X");
        ensure(exactRow(p,A,r,key.s2,p.n,c)==key.pub->U2[r*p.n+c],"reference U");
    }
    cout<<"[PASS] X and U: "<<lanes*lanes<<" entries per matrix"<<endl;
    vector<U> total(p.n,0);
    for(auto& s:list){
        auto [u,v]=challenges(p,s.item);
        for(int r=0;r<p.n;r++){
            uint64_t right=s.item.w[r];
            right+=exactRow(p,s.item.pk->X,r,u);
            right+=exactRow(p,s.item.pk->U2,r,v);
            auto left=exactRow(p,A,r,s.z);
            ensure(left==right%p.q,"reference single");
            total[r]=U((total[r]+right)%p.q);
        }
    }
    for(int r=0;r<p.n;r++)
        ensure(exactRow(p,A,r,b.sum)==total[r],"reference batch");
    cout<<"[PASS] Eq. 6: "<<list.size()*p.n<<" coordinates | Eq. 7: "<<p.n<<" coordinates"<<endl;
}
}
#endif
