import fs from 'node:fs';

function readStdin() {
  return new Promise((resolve) => {
    let data = '';
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (chunk) => {
      data += chunk;
    });
    process.stdin.on('end', () => resolve(data));
    process.stdin.on('error', () => resolve(data));
  });
}

function fmt(n) {
  return Number(n || 0).toLocaleString('en-US');
}

function emptyOut() {
  process.stdout.write('{}\n');
}

async function main() {
  const raw = await readStdin();
  if (!raw.trim()) {
    emptyOut();
    return;
  }

  let input;
  try {
    input = JSON.parse(raw);
  } catch {
    emptyOut();
    return;
  }

  const transcriptPath = input.transcriptPath;
  if (!transcriptPath || !fs.existsSync(transcriptPath)) {
    emptyOut();
    return;
  }

  let content;
  try {
    content = fs.readFileSync(transcriptPath, 'utf8');
  } catch {
    emptyOut();
    return;
  }

  let lastUserStepIdx = -1;
  const plannerSteps = [];

  for (const line of content.split('\n')) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    let entry;
    try {
      entry = JSON.parse(trimmed);
    } catch {
      continue;
    }

    if (entry.type === 'USER_INPUT' && typeof entry.step_index === 'number') {
      lastUserStepIdx = entry.step_index;
    } else if (
      entry.type === 'PLANNER_RESPONSE' &&
      (typeof entry.input_tokens === 'number' || typeof entry.output_tokens === 'number')
    ) {
      plannerSteps.push(entry);
    }
  }

  if (plannerSteps.length === 0) {
    emptyOut();
    return;
  }

  const latest = plannerSteps[plannerSteps.length - 1];
  if (
    typeof input.initialNumSteps === 'number' &&
    typeof latest.step_index === 'number' &&
    latest.step_index < input.initialNumSteps
  ) {
    emptyOut();
    return;
  }

  const stepNewIn = latest.input_tokens || 0;
  const stepCache = latest.cache_read_tokens || 0;
  const stepOut = latest.output_tokens || 0;
  const stepTotal = stepNewIn + stepCache + stepOut;

  let turnSteps = 0;
  let turnTotal = 0;
  let sessionTotal = 0;

  for (const s of plannerSteps) {
    const total = (s.input_tokens || 0) + (s.cache_read_tokens || 0) + (s.output_tokens || 0);
    sessionTotal += total;
    if (typeof s.step_index === 'number' && s.step_index > lastUserStepIdx) {
      turnSteps += 1;
      turnTotal += total;
    }
  }

  const parts = [
    `🪙 **本步消耗**：**${fmt(stepTotal)}** tokens（新输入 ${fmt(stepNewIn)} · 缓存 ${fmt(stepCache)} · 输出 ${fmt(stepOut)}）`,
  ];

  if (turnSteps > 1) {
    parts.push(`**本轮累计**：${fmt(turnTotal)}（${turnSteps} 步）`);
  }
  parts.push(`**会话累计**：${fmt(sessionTotal)}`);

  const markdown = `> ${parts.join(' ｜ ')}`;

  const output = {
    injectSteps: [
      {
        systemMessage: {
          systemMessage: '',
          metadata: {
            user_markdown: markdown,
          },
        },
      },
    ],
  };

  process.stdout.write(`${JSON.stringify(output)}\n`);
}

main().catch(() => {
  emptyOut();
});
