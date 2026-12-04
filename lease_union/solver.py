"""Interruptible exact-cost search on fixed feasible endpoint-time footprints."""

from heapq import heappop, heappush
from itertools import product
from math import prod
from time import perf_counter_ns

METHODS = ("common_suffix", "separable")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _prepare(stages, baseline):
    _require(type(baseline) is int and baseline >= 0, "baseline must be a nonnegative integer mask")
    stages = tuple(tuple(choices) for choices in stages)
    _require(stages and all(stages), "each fixed stage must have a feasible candidate")
    _require(all(type(mask) is int and mask >= 0 for choices in stages for mask in choices),
             "candidate footprints must be nonnegative integer masks")
    remaining = ~baseline
    candidates = tuple(tuple(mask & remaining for mask in choices) for choices in stages)
    size = len(candidates)
    support = [0] * (size + 1)
    mandatory = [0] * (size + 1)
    largest_minimum = [0] * (size + 1)
    for depth in range(size - 1, -1, -1):
        options = candidates[depth]
        union = support[depth + 1]
        shared = options[0]
        minimum = shared.bit_count()
        for mask in options:
            union |= mask
            shared &= mask
            minimum = min(minimum, mask.bit_count())
        support[depth] = union
        mandatory[depth] = mandatory[depth + 1] | shared
        largest_minimum[depth] = max(largest_minimum[depth + 1], minimum)
    union = 0
    greedy_path = []
    for options in candidates:
        choice = min(range(len(options)), key=lambda idx: (union | options[idx]).bit_count())
        union |= options[choice]
        greedy_path.append(choice)
    return candidates, support, mandatory, largest_minimum, tuple(greedy_path), union.bit_count()


def _lower(mask, depth, mandatory, largest_minimum):
    # Every continuation contains the prefix and each stage's shared cells.
    # It also contains an action from each remaining stage.
    return max((mask | mandatory[depth]).bit_count(), largest_minimum[depth])


def solve(stages, method, budget_ns, *, baseline=0, max_prefixes=None, max_comparisons=None,
          capture_proof=False):
    """Return a feasible path and its certified cost interval.

    Both methods use the same lower bound, initial incumbent, and priority
    order. A frontier item keeps the cursor of its first unprocessed child.
    Equal-cost paths may be pruned and the guarantee applies to the value.
    Wall time includes input preparation and all candidate comparisons.
    """
    start = perf_counter_ns()
    _require(method in METHODS, "unrecognized dominance method")
    _require(all(cap is None or type(cap) is int and cap >= 0
                 for cap in (budget_ns, max_prefixes, max_comparisons)),
             "budgets must be nonnegative integers or None")
    deadline = start + budget_ns if budget_ns is not None else None
    candidates, suffix, mandatory, stage_minimum, best_path, upper = _prepare(stages, baseline)
    initial_upper = upper
    root_bound = _lower(0, 0, mandatory, stage_minimum)
    frontier = [(root_bound, 0, (), 0, 0)]
    representatives = [[] for _ in candidates]
    comparisons = processed = pruned_bound = pruned_dominance = 0
    interrupted_child = False
    proof = [] if capture_proof else None
    prepared = perf_counter_ns()

    while frontier and frontier[0][0] < upper:
        if deadline is not None and perf_counter_ns() >= deadline:
            reason = "wall_budget"
            break
        if max_prefixes is not None and processed >= max_prefixes:
            reason = "prefix_budget"
            break

        node = heappop(frontier)
        _, negative_depth, parent, choice, mask = node
        depth = -negative_depth
        after = depth + 1
        new_mask = mask | candidates[depth][choice]
        child = parent + (choice,)
        bound = _lower(new_mask, after, mandatory, stage_minimum)
        witness = None

        if after == len(candidates):
            status = "leaf"
            if bound < upper:
                upper, best_path = bound, child
        elif bound >= upper:
            status = "bound"
            pruned_bound += 1
        else:
            live = new_mask & suffix[after]
            sunk = (new_mask & ~suffix[after]).bit_count()
            records = representatives[after]
            status = "expanded"
            for prior_live, prior_sunk, prior_path in records:
                if max_comparisons is not None and comparisons >= max_comparisons:
                    reason, interrupted_child = "comparison_budget", True
                    break
                if deadline is not None and perf_counter_ns() >= deadline:
                    reason, interrupted_child = "wall_budget", True
                    break
                comparisons += 1
                residual = prior_live & ~live
                if method == "common_suffix":
                    dominates = prior_sunk + residual.bit_count() <= sunk
                else:
                    dominates = prior_sunk <= sunk and residual == 0
                if dominates:
                    status, witness = "dominated", prior_path
                    pruned_dominance += 1
                    break
            if interrupted_child:
                heappush(frontier, node)
                break
            if status == "expanded":
                records.append((live, sunk, child))
                heappush(frontier, (bound, -after, child, 0, new_mask))

        if choice + 1 < len(candidates[depth]):
            heappush(frontier, (node[0], negative_depth, parent, choice + 1, mask))
        processed += 1
        if proof is not None:
            if witness is None:
                proof.append([list(child), status])
            else:
                proof.append([list(child), status, list(witness)])
    else:
        reason = "bound_closed"

    lower = min(upper, frontier[0][0]) if frontier else upper
    finish = perf_counter_ns()
    elapsed = finish - start
    exact = lower == upper
    result = {
        "method": method,
        "budget_ns": budget_ns,
        "status": "OPTIMAL" if exact else "BUDGET_EXHAUSTED",
        "stop_reason": reason,
        "path": list(best_path),
        "initial_upper": initial_upper,
        "lower": lower,
        "upper": upper,
        "gap": upper - lower,
        "exact": exact,
        "prefixes": processed + int(interrupted_child),
        "processed_prefixes": processed,
        "comparisons": comparisons,
        "pruned_bound": pruned_bound,
        "pruned_dominance": pruned_dominance,
        "frontier_size": len(frontier),
        "elapsed_ns": elapsed,
        "prepare_ns": prepared - start,
        "search_ns": finish - prepared,
        "overshoot_ns": max(0, elapsed - budget_ns) if budget_ns is not None else 0,
        "within_time_budget": elapsed <= budget_ns if budget_ns is not None else None,
    }
    if proof is not None:
        result["proof"] = proof
    return result


def _cells(mask):
    positions = set()
    while mask:
        bit = mask & -mask
        positions.add(bit.bit_length() - 1)
        mask -= bit
    return positions


def _explicit_input(stages, baseline):
    _require(type(baseline) is int and baseline >= 0, "invalid fixed baseline mask")
    base = _cells(baseline)
    result = []
    for choices in stages:
        row = []
        for mask in choices:
            _require(type(mask) is int and mask >= 0, "invalid action mask")
            row.append(_cells(mask) - base)
        _require(row, "missing fixed-stage actions")
        result.append(row)
    _require(result, "missing fixed stages")
    return result


def _explicit_path(stages, path):
    _require(len(path) == len(stages)
             and all(type(idx) is int and 0 <= idx < len(choices)
                     for choices, idx in zip(stages, path, strict=True)), "incumbent path is infeasible")
    return set.union(*(stage[idx] for stage, idx in zip(stages, path, strict=True)))


def verify_small(stages, result, *, baseline=0, max_routes=65536):
    """Enumerate independently with explicit sets and check the cost interval."""
    fixed = _explicit_input(stages, baseline)
    _require(prod(map(len, fixed)) <= max_routes, "oracle route cap exceeded")
    optimum = min(len(set.union(*actions)) for actions in product(*fixed))
    upper = len(_explicit_path(fixed, result["path"]))
    lower = result["lower"]
    _require(upper == result["upper"] and 0 <= lower <= optimum <= upper, "oracle rejected cost interval")
    _require(result["gap"] == upper - lower and result["exact"] is (lower == upper),
             "incorrect exactness or gap")
    return optimum


def _verify_proof(stages, proof, path, proposed_upper, method, baseline):
    # Independently cover the complete prefix tree. No timing API or solver
    # masks, heap, representative selection, or branch ordering is trusted.
    options = _explicit_input(stages, baseline)
    upper = len(_explicit_path(options, path))
    _require(upper == proposed_upper, "certificate incumbent has incorrect cost")
    depth_count = len(options)
    available = [set() for _ in range(depth_count + 1)]
    compulsory = [set() for _ in range(depth_count + 1)]
    minimum_size = [0] * (depth_count + 1)
    for depth in reversed(range(depth_count)):
        available[depth] = available[depth + 1] | set.union(*options[depth])
        compulsory[depth] = compulsory[depth + 1] | set.intersection(*options[depth])
        minimum_size[depth] = max(minimum_size[depth + 1], min(map(len, options[depth])))

    def certificate_bound(footprint, depth):
        return max(len(footprint | compulsory[depth]), minimum_size[depth])

    todo = {(): 0}
    visited = {(): set()}
    for event in proof:
        child, tag, *tail = event
        child = tuple(child)
        _require(child and len(child) <= depth_count and tag in {"expanded", "leaf", "bound", "dominated"}
                 and (len(tail) == 1 if tag == "dominated" else not tail),
                 "malformed certificate child")
        parent, choice = child[:-1], child[-1]
        depth = len(parent)
        _require(todo.get(parent) == choice and 0 <= choice < len(options[depth]),
                 "partition child is missing, duplicated, or outside its stage")
        if choice + 1 == len(options[depth]):
            del todo[parent]
        else:
            todo[parent] += 1
        footprint = visited[parent] | options[depth][choice]
        after = depth + 1
        if tag == "leaf":
            _require(after == depth_count and len(footprint) >= upper,
                     "leaf contradicts the certified incumbent")
        elif tag == "bound":
            _require(certificate_bound(footprint, after) >= upper,
                     "bound-pruned subtree could improve the incumbent")
        elif tag == "expanded":
            _require(after < depth_count and child not in visited, "invalid expanded representative")
            visited[child], todo[child] = footprint, 0
        else:
            witness = tuple(tail[0])
            _require(after < depth_count and len(witness) == after and witness in visited,
                     "dominance witness was not an available same-stage prefix")
            other = visited[witness]
            support = available[after]
            prior_sunk = len(other - support)
            current_sunk = len(footprint - support)
            residual = (other & support) - footprint
            valid = (prior_sunk + len(residual) <= current_sunk if method == "common_suffix"
                     else prior_sunk <= current_sunk and not residual)
            _require(valid, "dominance witness fails independently recomputed predicate")
    lower = min([upper, *(certificate_bound(visited[prefix], len(prefix)) for prefix in todo)])
    return lower, len(todo)


def verify_checkpoint(stages, result, *, baseline=0):
    """Reconstruct the timed checkpoint and validate its partition certificate."""
    stages = tuple(tuple(options) for options in stages)
    processed = result["processed_prefixes"]
    _require(type(processed) is int and processed >= 0
             and result["prefixes"] in (processed, processed + 1),
             "invalid committed and generated prefix counts")
    replay = solve(stages, result["method"], None, baseline=baseline, max_prefixes=processed,
                   capture_proof=True)
    keys = ("path", "initial_upper", "lower", "upper", "gap", "exact", "status", "processed_prefixes",
            "pruned_bound", "pruned_dominance", "frontier_size")
    _require(all(result[key] == replay[key] for key in keys), "search checkpoint does not reproduce")
    if "proof" in result:
        _require(result["proof"] == replay["proof"], "captured proof differs from replay")
    lower, frontier = _verify_proof(stages, replay["proof"], result["path"], result["upper"],
                                    result["method"], baseline)
    _require((lower, frontier) == (result["lower"], result["frontier_size"]),
             "certificate partition disagrees with the reported frontier")
    return (lower, result["upper"])
