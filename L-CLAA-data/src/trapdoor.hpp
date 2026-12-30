#pragma once
#include "core.hpp"
namespace lc {
// Finite precision instantiation of MP12, Algorithm 3 with tag I, q = 2^bits.
// All widths below are standard deviations, not the sqrt(2*pi)-scaled convention.
struct RoundTable {
    static constexpr int edge=26;
    array<double,2*edge+1> cdf{},envelope{};
    explicit RoundTable(){
        double sum=0;
        for(int j=-edge;j<=edge;j++){
            double a=max(0.,abs(j)-0.5);
            envelope[j+edge]=-a*a/(2*Params::round_sd*Params::round_sd);
            cdf[j+edge]=(sum+=exp(envelope[j+edge]));
        }
        for(double& v:cdf)v/=sum;
    }
    I draw(Random& rng,double mu) const {
        I near=I(round(mu));double delta=mu-near;
        for(;;){
            int i=int(lower_bound(cdf.begin(),cdf.end(),rng.unit())-cdf.begin());
            double d=i-edge-delta;
            if(rng.unit()<exp(-d*d/(2*Params::round_sd*Params::round_sd)-envelope[i]))
              return near+i-edge;
        }
    }
};
struct ParityTable {
    vector<double> cdf[2];vector<int> values[2];
    ParityTable(){
        for(int b=0;b<2;b++){
            double sum=0;
            for(int j=-50+b;j<=50;j+=2){
                values[b].push_back(j);
                cdf[b].push_back(sum+=exp(-j*j/(2*Params::g*Params::g)));
            }
            for(double& v:cdf[b])v/=sum;
        }
    }
    int draw(Random& rng,U b) const {
        auto it=lower_bound(cdf[b].begin(),cdf[b].end(),rng.unit());
        return values[b][it-cdf[b].begin()];
    }
};
struct Trapdoor {
    Params p;
    vector<U> A;
    vector<double> R,chol; // R is ternary. Double layout is used by BLAS.
    double bottom, cross;
    RoundTable rounding;
    ParityTable parity;
    explicit Trapdoor(Params par,Random& rng):p(par),A(p.n*p.m),
         R(size_t(p.w)*p.w),chol(R.size(),0){
        // A = [A0 | G - A0 R]. All records are generated in this process.
        const int n=p.n,w=p.w;
        for(auto& v:R)v=rng.ternary();
        vector<double> a(n*w),c(n*w);
        for(auto& v:a)v=U(rng())&p.mask;
        cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasNoTrans,n,w,w,1,a.data(),w,
                    R.data(),w,0,c.data(),w);
        for(int i=0;i<n;i++)for(int j=0;j<w;j++){
            U gadget=j/p.bits==i ? U(1)<<(j%p.bits) : 0;
            A[i*p.m+j]=U(a[i*w+j]);
            A[i*p.m+w+j]=(gadget-U(L(c[i*w+j])))&p.mask;
        }
        // Continuous part of perturbation covariance:
        // t I - g^2 [R;I][R;I]^T, t=s_key^2 - round_sd^2.
        // Condition the top on the bottom half. Only one w x w Cholesky is needed.
        double t=p.sk*p.sk-p.round_sd*p.round_sd, g2=p.g*p.g;
        bottom=sqrt(t-g2);cross=-g2/bottom;
        cblas_dsyrk(CblasColMajor,CblasLower,CblasTrans,w,w,
           -g2*t/(t-g2),R.data(),w,0,chol.data(),w);
        for(int i=0;i<w;i++)chol[i*size_t(w)+i]+=t;
        int info=0; char uplo='L'; int width=w;
        dpotrf_(&uplo,&width,chol.data(),&width,&info);
        ensure(info==0,"non positive perturbation covariance");
    }
    bool checkTrap() const {
        // Independent of the construction GEMM: verify A[R;I]v=Gv for
        // deterministic probes. The small profile also checks every column.
        const int w=p.w;const int count=p.n==8?w:4;
        for(int k=0;k<count;k++){
            vector<I> v(w),tv(p.m);vector<U> gv(p.n);
            for(int j=0;j<w;j++){
                v[j]=p.n==8 ? I(j==k) : I((U(j+17)*U(k+15371)*2654435761u)>>26)-32;
                tv[w+j]=v[j];gv[j/p.bits]=(gv[j/p.bits]+(U(v[j])<<(j%p.bits)))&p.mask;
            }
            for(int i=0;i<w;i++){
                I acc=0;for(int j=0;j<w;j++)acc+=I(R[i*w+j])*v[j];
                tv[i]=acc;
            }
            if(mv(p,A,tv)!=gv)return false;
        }
        return true;
    }
    vector<I> sampleD(Random& rng,const vector<U>& target) const {
        const int w=p.w,n=p.n;
        ensure(target.size()==size_t(n)*n,"SampleD target shape");
        normal_distribution<double> normal;
        vector<double> lo(w*n),hi(w*n);
        for(double& v:lo)v=normal(rng);
        for(double& v:hi)v=normal(rng);
        // chol is column-major lower triangular, i.e. upper in row-major.
        cblas_dtrmm(CblasRowMajor,CblasLeft,CblasUpper,CblasTrans,CblasNonUnit,
                    w,n,1,chol.data(),w,hi.data(),n);
        cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasNoTrans,w,n,w,cross,
                    R.data(),w,lo.data(),n,1,hi.data(),n);
        vector<I> S(2*w*n);
        for(int j=0;j<w*n;j++){
            S[j]=rounding.draw(rng,hi[j]);S[w*n+j]=rounding.draw(rng,bottom*lo[j]);
        }
        const auto offset=mm(p,A,S);
        // Each column is a separate target, processed together for throughput.
        // At each gadget bit sample the correct even/odd coset of 2Z.
        for(int i=0;i<n;i++)for(int col=0;col<n;col++){
            U residue=(target[i*n+col]-offset[i*n+col])&p.mask;
            for(int bit=0;bit<p.bits;bit++){
                int pos=(i*p.bits+bit)*n+col;
                int z=parity.draw(rng,residue&1);
                lo[pos]=z;S[w*n+pos]+=z;
                residue=((residue-U(z))&p.mask)>>1;
            }
        }
        cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasNoTrans,w,n,w,1,
                    R.data(),w,lo.data(),n,0,hi.data(),n);
        for(int i=0;i<w*n;i++)S[i]+=I(hi[i]);
        return S;
    }
};
}
