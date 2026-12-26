use bevy_ecs::prelude::*;
use std::{env, process::ExitCode, time::Instant};

#[derive(Component)]
struct Position(i32, i32);

#[derive(Component)]
struct Velocity(i32, i32);

fn argument(s: &str, max: i32) -> Option<i32> {
    let value = s.parse().ok()?;
    (s.bytes().all(|c| c.is_ascii_digit()) && (1..=max).contains(&value)).then_some(value)
}

fn main() -> ExitCode {
    let args: Vec<_> = env::args().skip(1).collect();
    let [n, t] = args.as_slice() else {
        return ExitCode::FAILURE;
    };
    let (Some(n), Some(t)) = (argument(n, 1_000_000), argument(t, 10_000)) else {
        return ExitCode::FAILURE;
    };

    let start = Instant::now();
    let mut world = World::new();
    for i in 0..n {
        let p = Position(i % 1024, i % 257);
        if i % 4 == 0 {
            world.spawn(p);
        } else {
            world.spawn((p, Velocity(i % 7 - 3, i % 11 - 5)));
        }
    }
    let mut movers = world.query::<(&mut Position, &Velocity)>();
    let built = Instant::now();
    for _ in 0..t {
        movers.iter_mut(&mut world).for_each(|(mut p, v)| {
            p.0 += v.0;
            p.1 += v.1;
        });
    }
    let end = Instant::now();

    let matched = movers.iter(&world).count();
    let (mut sx, mut sy, mut squared, mut count) = (0_i64, 0_i64, 0_i64, 0);
    for p in world.query::<&Position>().iter(&world) {
        let (x, y) = (i64::from(p.0), i64::from(p.1));
        sx += x;
        sy += y;
        squared += x * x + y * y;
        count += 1;
    }
    assert_eq!(count, n);
    let build_ns = (built - start).as_nanos();
    let step_ns = (end - built).as_nanos();
    println!("{n} {t} {matched} {sx} {sy} {squared} {build_ns} {step_ns}");
    ExitCode::SUCCESS
}
