use tch::nn::{self, FuncT};

pub fn hrir_decoder(
    vs: &nn::Path,
    hrir_sample_length: i64,
    encoding_length: i64,
    cond_dim: i64,
) -> FuncT<'static> {
    let linear1 = nn::linear(
        vs / "decoder" / "0",
        encoding_length + cond_dim,
        128,
        Default::default(),
    );
    let linear2 = nn::linear(vs / "decoder" / "2", 128, 256, Default::default());
    let linear3 = nn::linear(
        vs / "decoder" / "4",
        256,
        hrir_sample_length,
        Default::default(),
    );

    nn::func_t(move |xs, train| {
        xs.apply_t(&linear1, train)
            .relu()
            .apply_t(&linear2, train)
            .relu()
            .apply_t(&linear3, train)
            .tanh()
    })
}
