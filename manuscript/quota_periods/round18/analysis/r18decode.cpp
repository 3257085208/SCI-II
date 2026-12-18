#include <cstdint>
#include <cstddef>
#include <stdexcept>
extern "C" int decode(const unsigned char *p, size_t len, int64_t *out,
                      int64_t *counts, int stages, int64_t cap){
    const auto end=p+len;
    auto byte=[&]()->int{ if(p>=end) throw std::runtime_error("short stream"); return *p++; };
    auto var=[&]()->int64_t{
        int64_t v=0;
        for(int i=0;i<35;i+=7){
            int b=byte(); v|=int64_t(b&127)<<i;
            if(b<128)return v;
        }
        throw std::runtime_error("invalid time");
    };
    try{
        int64_t used=0;
        for(int j=0;j<stages;j++){
            int64_t n=var(), a=0;
            if(n<0 || n>cap-used)return 1;
            counts[j]=n;
            for(int64_t i=0;i<n;i++){
                int k=byte();
                a+=var();
                int64_t s=a+var();
                int64_t d=s+var();
                if(k>=16 || a<0 || d>1000000000000LL)return 2;
                *out++=a;*out++=s;*out++=d;
            }
            used+=n;
        }
        return used!=cap || p!=end ? 3 : 0;
    }catch(...){return 4;}
}
