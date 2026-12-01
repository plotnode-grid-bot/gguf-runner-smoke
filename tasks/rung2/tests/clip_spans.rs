use sol::clip_spans;

#[test]
fn example_adjacent_stays_split() {
    assert_eq!(clip_spans(&[(1, 3), (4, 6)], 10), vec![(1, 3), (4, 6)]);
}

#[test]
fn empty_input() {
    assert_eq!(clip_spans(&[], 10), Vec::<(u32, u32)>::new());
}

#[test]
fn shared_endpoint_merges() {
    assert_eq!(clip_spans(&[(1, 3), (3, 5)], 10), vec![(1, 5)]);
}

#[test]
fn inverted_is_dropped() {
    assert_eq!(clip_spans(&[(8, 2), (1, 1)], 10), vec![(1, 1)]);
}

#[test]
fn clip_hi_and_drop_past_the_limit() {
    assert_eq!(clip_spans(&[(9, 12), (11, 14), (0, 0)], 10), vec![(0, 0), (9, 10)]);
}

#[test]
fn unsorted_overlap_merges() {
    assert_eq!(clip_spans(&[(5, 7), (1, 4), (4, 5)], 20), vec![(1, 7)]);
}

#[test]
fn nested_range_is_absorbed() {
    assert_eq!(clip_spans(&[(2, 2), (1, 6)], 10), vec![(1, 6)]);
}

#[test]
fn duplicate_ranges_collapse() {
    assert_eq!(clip_spans(&[(1, 2), (1, 2)], 10), vec![(1, 2)]);
}

#[test]
fn limit_zero_keeps_the_origin() {
    assert_eq!(clip_spans(&[(0, 5), (1, 1)], 0), vec![(0, 0)]);
}
