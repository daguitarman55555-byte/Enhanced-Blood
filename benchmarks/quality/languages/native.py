import time
def value(i,n,mode):
    if mode==1:return i%16
    if mode==2:return i
    if mode==3:return n-i
    return ((i*2654435761)^((i+17)*2246822519))&0xffffffff

def main():
    for n in (4,8,16,64,256,4096):
        a=[value(i,65536,0) for i in range(65536)];elapsed=0
        y=[0]*(65536//n)
        for r in range(9):
            a[0]=value(0,65536,0)^r
            t=time.perf_counter_ns()
            for i in range(len(y)):y[i]=sum(a[i*n:(i+1)*n])
            elapsed+=time.perf_counter_ns()-t
        print(f"row,{n},0,{elapsed},"+",".join(map(str,y)))
    for n in (256,16384):
        for mode in range(4):
            a=[value(i,n,mode) for i in range(n)];elapsed=0
            for _ in range(9):
                b=a.copy();t=time.perf_counter_ns();b.sort();elapsed+=time.perf_counter_ns()-t
            print(f"sort,{n},{mode},{elapsed},"+",".join(map(str,b)))
if __name__=="__main__":main()
