import json
import os
import sys


def fmt(n):
    return f"{int(n or 0):,}"


def empty_out():
    sys.stdout.write("{}\n")


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        empty_out()
        return

    try:
        payload = json.loads(raw)
    except Exception:
        empty_out()
        return

    transcript_path = payload.get("transcriptPath")
    if not transcript_path or not os.path.isfile(transcript_path):
        empty_out()
        return

    last_user_step_idx = -1
    planner_steps = []

    try:
        with open(transcript_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except Exception:
                    continue

                step_type = entry.get("type")
                step_idx = entry.get("step_index")
                if step_type == "USER_INPUT" and isinstance(step_idx, int):
                    last_user_step_idx = step_idx
                elif step_type == "PLANNER_RESPONSE" and (
                    isinstance(entry.get("input_tokens"), (int, float))
                    or isinstance(entry.get("output_tokens"), (int, float))
                ):
                    planner_steps.append(entry)
    except Exception:
        empty_out()
        return

    if not planner_steps:
        empty_out()
        return

    latest = planner_steps[-1]
    initial_num_steps = payload.get("initialNumSteps")
    latest_idx = latest.get("step_index")
    if (
        isinstance(initial_num_steps, int)
        and isinstance(latest_idx, int)
        and latest_idx < initial_num_steps
    ):
        empty_out()
        return

    step_new_in = int(latest.get("input_tokens") or 0)
    step_cache = int(latest.get("cache_read_tokens") or 0)
    step_out = int(latest.get("output_tokens") or 0)
    step_total = step_new_in + step_cache + step_out

    turn_steps = 0
    turn_total = 0
    session_total = 0

    for s in planner_steps:
        total = (
            int(s.get("input_tokens") or 0)
            + int(s.get("cache_read_tokens") or 0)
            + int(s.get("output_tokens") or 0)
        )
        session_total += total
        s_idx = s.get("step_index")
        if isinstance(s_idx, int) and s_idx > last_user_step_idx:
            turn_steps += 1
            turn_total += total

    parts = [
        f"🪙 **本步消耗**：**{fmt(step_total)}** tokens（新输入 {fmt(step_new_in)} · 缓存 {fmt(step_cache)} · 输出 {fmt(step_out)}）"
    ]
    if turn_steps > 1:
        parts.append(f"**本轮累计**：{fmt(turn_total)}（{turn_steps} 步）")
    parts.append(f"**会话累计**：{fmt(session_total)}")

    markdown = "> " + " ｜ ".join(parts)

    out = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": "",
                    "metadata": {
                        "user_markdown": markdown,
                    },
                }
            }
        ]
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        empty_out()
