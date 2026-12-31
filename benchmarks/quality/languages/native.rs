use std::hint::black_box;
use std::io::{self, Write};
use std::time::Instant;
fn value(i:u64,n:u64,mode:u64)->u32 {
    match mode {1=>(i%16) as u32,2=>i as u32,3=>(n-i) as u32,_=>((i.wrapping_mul(2654435761))^((i+17).wrapping_mul(2246822519))) as u32}
}
#[inline(never)]
fn rows(a:&[u32],y:&mut [u64],n:usize){
    assert!(n!=0 && a.len()%n==0 && y.len()==a.len()/n);
    for (dst,row) in y.iter_mut().zip(a.chunks_exact(n)){*dst=row.iter().map(|&x|u64::from(x)).sum();}
}
fn main()->io::Result<()>{
    let mut out=io::BufWriter::new(io::stdout().lock());
    for n in [4usize,8,16,64,256,4096] {
        let mut a:Vec<u32>=(0..65536).map(|i|value(i,65536,0)).collect();
        let mut y=vec![0u64;65536/n];let mut elapsed=0u128;
        for r in 0..9{a[0]=value(0,65536,0)^r as u32;let t=Instant::now();rows(&a,&mut y,n);elapsed+=t.elapsed().as_nanos();black_box(y[r%y.len()]);}
        write!(out,"row,{n},0,{elapsed}")?;for v in y{write!(out,",{v}")?;}writeln!(out)?;
    }
    for n in [256usize,16384]{for mode in 0..4u64{
        let input:Vec<u32>=(0..n).map(|i|value(i as u64,n as u64,mode)).collect();
        let mut a=Vec::new();let mut elapsed=0u128;
        for r in 0..9{a.clone_from(&input);let t=Instant::now();a.sort_unstable();elapsed+=t.elapsed().as_nanos();black_box(a[r%n]);}
        write!(out,"sort,{n},{mode},{elapsed}")?;for v in a{write!(out,",{v}")?;}writeln!(out)?;
    }}
    Ok(())
}
