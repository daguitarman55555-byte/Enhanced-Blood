const std=@import("std");
fn value(i:u64,n:u64,mode:u64) u32 {
    return switch(mode) {
        1=>@intCast(i%16),2=>@intCast(i),3=>@intCast(n-i),
        else=>@truncate((i*%2654435761)^((i+17)*%2246822519)),
    };
}
noinline fn rows(a:[]const u32,y:[]u64,n:usize) void {
    // Explicit shape check remains in ReleaseFast just as in C.
    if(n==0 or a.len%n!=0 or y.len!=a.len/n) @panic("shape");
    for(y,0..) |*dst,i| {
        var s:u64=0;
        for(a[i*n..(i+1)*n]) |v| s+=v;
        dst.*=s;
    }
}
pub fn main() !void {
    var buffered=std.io.bufferedWriter(std.io.getStdOut().writer());
    const out=buffered.writer();
    const allocator=std.heap.page_allocator;
    const a=try allocator.alloc(u32,65536);defer allocator.free(a);
    var timer=try std.time.Timer.start();
    for([_]usize{4,8,16,64,256,4096}) |n| {
        const y=try allocator.alloc(u64,a.len/n);defer allocator.free(y);
        for(a,0..) |*v,i| v.*=value(i,a.len,0);
        var elapsed:u64=0;
        for(0..9) |r| {
            a[0]=value(0,a.len,0)^@as(u32,@intCast(r));
            timer.reset();rows(a,y,n);elapsed+=timer.read();
            std.mem.doNotOptimizeAway(y[r%y.len]);
        }
        try out.print("row,{d},0,{d}",.{n,elapsed});
        for(y) |v| try out.print(",{d}",.{v});
        try out.writeByte('\n');
    }
    for([_]usize{256,16384}) |n| {
        const input=try allocator.alloc(u32,n);defer allocator.free(input);
        const b=try allocator.alloc(u32,n);defer allocator.free(b);
        for(0..4) |mode| {
            for(input,0..) |*v,i| v.*=value(i,n,mode);
            var elapsed:u64=0;
            for(0..9) |r| {
                @memcpy(b,input);timer.reset();std.mem.sort(u32,b,{},comptime std.sort.asc(u32));elapsed+=timer.read();
                std.mem.doNotOptimizeAway(b[r%n]);
            }
            try out.print("sort,{d},{d},{d}",.{n,mode,elapsed});
            for(b) |v| try out.print(",{d}",.{v});
            try out.writeByte('\n');
        }
    }
    try buffered.flush();
}
