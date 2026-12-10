#include <stdio.h>
static int R(int c){return c/4+2;} static int S(int c){return c%4;}
static int cat3(int a,int b,int c){int v[3]={R(a),R(b),R(c)};
 for(int i=0;i<3;i++)for(int j=i+1;j<3;j++)if(v[j]>v[i]){int t=v[i];v[i]=v[j];v[j]=t;}
 int fl=S(a)==S(b)&&S(b)==S(c); int dist=v[0]!=v[1]&&v[1]!=v[2];
 int sh=!dist?0:(v[0]-v[2]==2?v[0]:((v[0]==14&&v[1]==3&&v[2]==2)?3:0));
 if(fl&&sh==14)return 6; if(fl&&sh)return 5; if(v[0]==v[2])return 4; if(sh)return 3; if(fl)return 2; if(v[0]==v[1]||v[1]==v[2])return 1; return 0;}
int main(){ long n[7]={0},N=0; for(int a=0;a<52;a++)for(int b=a+1;b<52;b++)for(int c=b+1;c<52;c++){n[cat3(a,b,c)]++;N++;}
 int pay[7]={-1,1,3,6,30,40,50}; double ev=0; for(int k=0;k<7;k++){ev+=n[k]*(double)pay[k]; printf("cat %d: %ld (%.3f%%)\n",k,n[k],100.0*n[k]/N);}
 printf("3 Card Bonus on the community cards, official 50/40/30/6/3/1: house edge %.3f%%\n",-ev/N*100);}
