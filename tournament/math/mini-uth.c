#include <stdio.h>
#include <string.h>
// card: r 2..14 = c/4+2, s = c%4
static int R(int c){return c/4+2;} static int S(int c){return c%4;}
// score3 -> int key: cat*1e6 + tie
static long s3(int a,int b,int c){int v[3]={R(a),R(b),R(c)};
 for(int i=0;i<3;i++)for(int j=i+1;j<3;j++)if(v[j]>v[i]){int t=v[i];v[i]=v[j];v[j]=t;}
 int fl=S(a)==S(b)&&S(b)==S(c); int dist=v[0]!=v[1]&&v[1]!=v[2];
 int sh=!dist?0:(v[0]-v[2]==2?v[0]:((v[0]==14&&v[1]==3&&v[2]==2)?3:0));
 if(fl&&sh==14)return 6000000+14; if(fl&&sh)return 5000000+sh; if(v[0]==v[2])return 4000000+v[0];
 if(sh)return 3000000+sh; if(fl)return 2000000+v[0]*10000+v[1]*100+v[2];
 if(v[0]==v[1])return 1000000+v[0]*100+v[2]; if(v[1]==v[2])return 1000000+v[1]*100+v[0];
 return v[0]*10000+v[1]*100+v[2];}
static long best(int h,int*cm,int n){long b=-1;for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){long s=s3(h,cm[i],cm[j]);if(s>b)b=s;}return b;}
static int blindpay(int cat){return cat==6?40:cat==5?8:cat==4?5:cat==3?1:0;}
int main(){
 double totEV=0; long nP=0; double play3=0, playflop=0; long fpc[7]={0},tot3=0;
 for(int p=0;p<52;p++){
  double ev3sum=0, evchk_sum=0; long nflop=0;
  for(int f1=0;f1<52;f1++){ if(f1==p)continue;
   for(int f2=f1+1;f2<52;f2++){ if(f2==p)continue;
    double ev2sum=0, evrivsum=0; long nr=0;
    for(int r=0;r<52;r++){ if(r==p||r==f1||r==f2)continue;
      int cm[3]={f1,f2,r}; long ph=best(p,cm,3); int cat=ph/1000000;
      double w=0,l=0,t=0; int nd=0;
      for(int d=0;d<52;d++){ if(d==p||d==f1||d==f2||d==r)continue;
        long dh=best(d,cm,3); if(ph>dh)w++; else if(ph<dh)l++; else t++; nd++; }
      w/=nd;l/=nd; double B=blindpay(cat);
      // EV for play k: win: 1 + B + k ; lose: -(2+k)
      double ev1=w*(1+B+1)-l*3, ev2=w*(1+B+2)-l*4, ev3=w*(1+B+3)-l*5;
      double riv=ev1>-2?ev1:-2;
      ev2sum+=ev2; evrivsum+=riv; ev3sum+=ev3; nr++;
    }
    double e2=ev2sum/nr, ec=evrivsum/nr; double fbest=e2>ec?e2:ec; if(e2>ec) playflop++;
    evchk_sum+=fbest; nflop++;
   }}
  double e3=ev3sum/(nflop*49.0), ec=evchk_sum/nflop; double pe=e3>ec?e3:ec;
  printf("hole %2d: 3x %.4f check %.4f -> %s\n",R(p),e3,ec,e3>ec?"RAISE":"check");
  totEV+=pe; nP++;
 }
 printf("EV per ante (2 units staked ante+blind): %.5f  => house edge per ante %.3f%%\n", totEV/nP, -totEV/nP*100);
 // side bets: player's final hand cats over p + 3 community
 for(int p=0;p<52;p++)for(int a=0;a<52;a++)for(int b=a+1;b<52;b++)for(int c=b+1;c<52;c++){ if(a==p||b==p||c==p)continue; int cm[3]={a,b,c}; fpc[best(p,cm,3)/1000000]++; tot3++; }
 int FP[7]={-1,-1,1,2,10,40,200}, BN[7]={-1,1,3,6,30,40,50};
 double efp=0,ebn=0; for(int i=0;i<7;i++){ efp+=(double)fpc[i]/tot3*(FP[i]); ebn+=(double)fpc[i]/tot3*(BN[i]); printf("cat %d %.5f\n",i,(double)fpc[i]/tot3);} 
 printf("Flush Plus edge %.2f%%  Bonus edge %.2f%%\n",-efp*100,-ebn*100);
}
