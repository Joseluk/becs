use bevy_ecs::{entity::EntityHashSet, prelude::*};
use std::{
    env,
    io::{self, Write},
    process::ExitCode,
    time::{Duration, Instant},
};

#[derive(Component)]
#[component(storage = "SparseSet")]
struct Score(u64);

#[derive(Component)]
#[component(storage = "SparseSet")]
struct Stamp(u64);

#[derive(Component)]
struct Word(u64);

#[derive(Component)]
struct Bit<const B: u8>;

#[derive(Component)]
#[relationship(relationship_target = Sources)]
struct Follows(Entity);

#[derive(Component)]
#[relationship_target(relationship = Follows)]
struct Sources(EntityHashSet);

struct Report {
    start: Instant,
    setup: Duration,
    edits: Duration,
    steps: Duration,
    trace: Vec<(u64, u64)>,
}

impl Report {
    fn new(ticks: usize) -> Self {
        let trace = Vec::with_capacity(ticks);
        Self {
            start: Instant::now(),
            setup: Duration::ZERO,
            edits: Duration::ZERO,
            steps: Duration::ZERO,
            trace,
        }
    }

    fn header(&self, out: &mut impl Write, name: &str, n: usize) {
        writeln!(
            out,
            "{name} {n} {} {} {} {}",
            self.trace.len(),
            self.setup.as_nanos(),
            self.edits.as_nanos(),
            self.steps.as_nanos()
        )
        .unwrap();
        for (count, sum) in &self.trace {
            writeln!(out, "{count} {sum}").unwrap();
        }
    }
}

fn sparse(n: usize, ticks: usize, out: &mut impl Write) {
    let mut time = Report::new(ticks);
    let mut world = World::new();
    let mut ids = Vec::with_capacity(n);
    for i in 0..n {
        let mut row = world.spawn_empty();
        if i % 16 < 2 {
            row.insert(Score(i as u64 + 1));
        }
        if i % 9 < 2 {
            row.insert(Stamp(1));
        }
        ids.push(row.id());
    }
    let mut query = world.query_filtered::<&mut Score, With<Stamp>>();
    time.setup = time.start.elapsed();
    for t in 0..ticks {
        let start = Instant::now();
        for i in (t % 16..n).step_by(16) {
            world.entity_mut(ids[i]).remove::<Score>();
        }
        for i in ((t + 2) % 16..n).step_by(16) {
            world.entity_mut(ids[i]).insert(Score((i + t + 2) as u64));
        }
        for i in (t % 9..n).step_by(9) {
            world.entity_mut(ids[i]).remove::<Stamp>();
        }
        for i in ((t + 2) % 9..n).step_by(9) {
            world.entity_mut(ids[i]).insert(Stamp((t + 2) as u64));
        }
        let edited = Instant::now();
        let (mut count, mut sum) = (0, 0);
        for mut score in query.iter_mut(&mut world) {
            score.0 += t as u64 + 1;
            count += 1;
            sum += score.0;
        }
        time.steps += edited.elapsed();
        time.edits += edited - start;
        time.trace.push((count, sum));
    }
    time.header(out, "sparse", n);
    for id in ids {
        let row = world.entity(id);
        let x = row.get::<Score>().map(|v| v.0);
        let y = row.get::<Stamp>().map(|v| v.0);
        assert!(x != Some(0) && y != Some(0));
        writeln!(out, "{} {}", x.unwrap_or(0), y.unwrap_or(0)).unwrap();
    }
}

fn relations(n: usize, ticks: usize, out: &mut impl Write) {
    let mut time = Report::new(ticks);
    let mut world = World::new();
    let mut targets: Vec<_> = (1..=64).map(|j| world.spawn(Word(j)).id()).collect();
    let mut ids = Vec::with_capacity(n);
    for i in 0..n {
        let target = targets[(i / 8 + 7 * (i % 8)) % 64];
        ids.push(world.spawn((Word(i as u64 + 1), Follows(target))).id());
    }
    time.setup = time.start.elapsed();
    for t in 0..ticks {
        let start = Instant::now();
        for i in (t % 8..n).step_by(8) {
            let target = targets[(i / 8 + 7 * t + 1) % 64];
            world.entity_mut(ids[i]).insert(Follows(target));
        }
        let j = (13 * t + 1) % 64;
        let old = targets[j];
        world.despawn(old);
        targets[j] = world.spawn(Word(j as u64 + 1)).id();
        let edited = Instant::now();

        let (mut count, mut sum) = (0, 0);
        for (i, &id) in ids.iter().enumerate() {
            if let Some(link) = world.get::<Follows>(id) {
                count += 1;
                sum += (i as u64 + 1) * world.get::<Word>(link.0).unwrap().0;
            }
        }
        let (mut reverse, mut weight) = (0, 0);
        for (j, &target) in targets.iter().enumerate() {
            if let Some(sources) = world.get::<Sources>(target) {
                for &id in &sources.0 {
                    reverse += 1;
                    weight += (j as u64 + 1) * world.get::<Word>(id).unwrap().0;
                }
            }
        }
        time.steps += edited.elapsed();
        time.edits += edited - start;
        assert!(world.get_entity(old).is_err());
        assert_eq!((count, sum), (reverse, weight));
        time.trace.push((count, sum));
    }

    let mut incoming = vec![0; n];
    for (j, &target) in targets.iter().enumerate() {
        assert_eq!(world.get::<Word>(target).unwrap().0, j as u64 + 1);
        if let Some(sources) = world.get::<Sources>(target) {
            for &id in &sources.0 {
                let i = world.get::<Word>(id).unwrap().0 as usize - 1;
                assert_eq!(ids[i], id);
                assert_eq!(incoming[i], 0);
                incoming[i] = j + 1;
            }
        }
    }
    time.header(out, "relations", n);
    for (i, id) in ids.into_iter().enumerate() {
        assert_eq!(world.get::<Word>(id).unwrap().0, i as u64 + 1);
        let target = world.get::<Follows>(id).map_or(0, |link| {
            let key = world.get::<Word>(link.0).unwrap().0 as usize;
            assert_eq!(targets[key - 1], link.0);
            key
        });
        writeln!(out, "{target} {}", incoming[i]).unwrap();
    }
}

fn fragmented(n: usize, ticks: usize, out: &mut impl Write) {
    let mut time = Report::new(ticks);
    let mut world = World::new();
    let mut ids = Vec::with_capacity(n);
    for i in 0..n {
        let mut row = world.spawn(Word(i as u64 + 1));
        macro_rules! attach {
            ($($b:literal),*) => { $(if i & (1 << $b) != 0 { row.insert(Bit::<$b>); })* };
        }
        attach!(0, 1, 2, 3, 4, 5, 6);
        ids.push(row.id());
    }
    let mut query = world.query_filtered::<&mut Word, (With<Bit<0>>, Without<Bit<1>>)>();
    time.setup = time.start.elapsed();
    for t in 0..ticks {
        let start = Instant::now();
        let (mut count, mut sum) = (0, 0);
        for mut word in query.iter_mut(&mut world) {
            word.0 += t as u64 + 1;
            count += 1;
            sum += word.0;
        }
        time.steps += start.elapsed();
        time.trace.push((count, sum));
    }
    time.header(out, "fragmented", n);
    for id in ids {
        let row = world.entity(id);
        macro_rules! mask {
            ($($b:literal),*) => { 0 $(| (u32::from(row.contains::<Bit<$b>>()) << $b))* };
        }
        writeln!(
            out,
            "{} {}",
            row.get::<Word>().unwrap().0,
            mask!(0, 1, 2, 3, 4, 5, 6)
        )
        .unwrap();
    }
}

fn number(text: &str, max: usize) -> Option<usize> {
    let value = text.parse().ok()?;
    (text.bytes().all(|c| c.is_ascii_digit()) && (1..=max).contains(&value)).then_some(value)
}

fn main() -> ExitCode {
    let args: Vec<_> = env::args().skip(1).collect();
    let [name, n, ticks] = args.as_slice() else {
        return ExitCode::FAILURE;
    };
    let (Some(n), Some(ticks)) = (number(n, 1_000_000), number(ticks, 1_000)) else {
        return ExitCode::FAILURE;
    };
    let mut out = io::BufWriter::new(io::stdout().lock());
    match name.as_str() {
        "sparse" => sparse(n, ticks, &mut out),
        "relations" => relations(n, ticks, &mut out),
        "fragmented" => fragmented(n, ticks, &mut out),
        _ => return ExitCode::FAILURE,
    }
    out.flush().unwrap();
    ExitCode::SUCCESS
}
