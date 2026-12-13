use bevy::prelude::*;

use crate::{
    generator::hrir::generate_hrir, render::plugin::RenderPlugin, ui::plugin::UiPlugin,
    world::plugin::WorldPlugin,
};
pub mod components;
pub mod constants;
pub mod generator;
pub mod render;
pub mod ui;
pub mod world;

fn main() {
    let a = generate_hrir();

    match a {
        Ok(()) => println!("ok"),
        Err(err) => panic!("Error loading weights: {err:?}"),
    }

    App::new()
        .add_plugins((DefaultPlugins, UiPlugin, WorldPlugin, RenderPlugin))
        .run();
}
