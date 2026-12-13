use tch::{
    TchError, Tensor,
    nn::{ModuleT, VarStore},
};

use crate::generator::model::hrir_decoder;

pub fn generate_hrir() -> Result<(), TchError> {
    println!("Cuda available: {}", tch::Cuda::is_available());
    let device = tch::Device::cuda_if_available();

    let mut vs = VarStore::new(device);
    let decoder = hrir_decoder(&vs.root(), 512i64, 20i64, 2i64);

    for (name, _) in vs.variables_.lock().unwrap().named_variables.iter_mut() {
        println!("{:?}", name);
    }
    vs.load("assets/safetensors/decoder.safetensors")?;

    let mut encoding = [0i32; 20];
    rand::fill(&mut encoding);
    let mut encoding = encoding.map(|e| e as f32 / i64::MAX as f32 * 1e10).to_vec();
    encoding.append(&mut vec![0f32, 0f32]);
    let z = Tensor::from_slice(encoding.as_slice()).to(device);
    z.print();

    let out = decoder.forward_t(&z, false);
    out.print();
    Ok(())
}
