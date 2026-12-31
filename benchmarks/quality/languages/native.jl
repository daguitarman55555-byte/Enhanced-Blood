function value(i,n,mode)
    mode==1 && return UInt32(i%16)
    mode==2 && return UInt32(i)
    mode==3 && return UInt32(n-i)
    return UInt32((UInt64(i)*2654435761 ⊻ UInt64(i+17)*2246822519)&0xffffffff)
end
@noinline function rows!(a,y,n)
    @assert n>0 && length(a)%n==0 && length(y)==length(a)÷n
    @inbounds for i in eachindex(y)
        s=UInt64(0)
        for j in 1:n
            s+=UInt64(a[(i-1)*n+j])
        end
        y[i]=s
    end
end
function run(emit)
    for n in (4,8,16,64,256,4096)
        a=[value(i,65536,0) for i in 0:65535]
        y=zeros(UInt64,65536÷n);elapsed=UInt64(0)
        for r in 0:8
            a[1]=value(0,65536,0) ⊻ UInt32(r)
            t=time_ns();rows!(a,y,n);elapsed+=time_ns()-t
        end
        emit && println("row,",n,",0,",elapsed,",",join(y,","))
    end
    for n in (256,16384),mode in 0:3
        input=[value(i,n,mode) for i in 0:n-1];elapsed=UInt64(0);a=copy(input)
        for r in 0:8
            copyto!(a,input);t=time_ns();sort!(a);elapsed+=time_ns()-t
        end
        emit && println("sort,",n,",",mode,",",elapsed,",",join(a,","))
    end
end
run(false) # JIT warm-up; process wall time still includes it.
run(true)
