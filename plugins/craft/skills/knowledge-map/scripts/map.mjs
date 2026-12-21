import { readFileSync, writeFileSync } from 'node:fs'
import { extname } from 'node:path'
import { check, createGraph, render } from '../assets/engine.mjs'

const help = `用法（从工作目录运行，脚本路径指向已安装的 Skill）
  node scripts/map.mjs check 地图.json                  校验结构、引用和主题
  node scripts/map.mjs find 地图.json 关键词或ID         查询节点、路径和正文
  node scripts/map.mjs build 地图.json 地图.html         校验并生成离线导图
目标已存在时请换一个文件名。输入和输出路径相对于当前工作目录。`

function readSource(path) {
  const raw = readFileSync(path, 'utf8').replace(/^\uFEFF/, '')
  try {
    return JSON.parse(raw)
  } catch (error) {
    const match = error.message.match(/position (\d+)/)
    const line = match ? raw.slice(0, Number(match[1])).split('\n').length : null
    throw Error(
      'JSON 格式有误' + (line ? '，请检查第 ' + line + ' 行附近' : '，请检查引号、括号和逗号'),
    )
  }
}

function run([command, file, arg, ...rest]) {
  if (!command || command === '--help') return console.log(help)
  if (!file || rest.length || !['check', 'find', 'build'].includes(command)) throw Error(help)
  if (command === 'check' ? arg !== undefined : !arg?.trim()) throw Error(help)
  if (extname(file).toLowerCase() !== '.json') throw Error('输入应为可编辑的 .json 源文件')
  const data = check(readSource(file))
  if (command === 'find') {
    const graph = createGraph(data, data)
    const matches = graph.search(arg)
    if (!matches.length) return console.log('没有匹配节点，请尝试更短的关键词或节点 ID。')
    for (const n of matches.slice(0, 8)) {
      console.log([...n.path, n.id].map((id) => graph.get(id).title).join(' › '))
      console.log(
        JSON.stringify(
          data.nodes.find((item) => item.id === n.id),
          null,
          2,
        ),
      )
    }
    if (matches.length > 8)
      console.log('共匹配', matches.length, '项，仅列前 8 项。请用 ID 精确查询。')
    return
  }
  console.log('校验通过，', data.nodes.length, '个节点，', data.maps.length, '张主题图。')
  if (command === 'build') {
    if (extname(arg).toLowerCase() !== '.html') throw Error('输出文件名应以 .html 结尾')
    writeFileSync(arg, render(data), { flag: 'wx' })
    console.log('已生成可离线打开的知识地图', arg)
  }
}

try {
  run(process.argv.slice(2))
} catch (error) {
  const reasons = {
    ENOENT: '找不到源文件或输出目录',
    EEXIST: '目标文件已存在，请改用新文件名',
    EACCES: '没有读写权限',
    EPERM: '操作未获许可',
    EISDIR: '请指定文件名',
    ENOSPC: '磁盘空间不足',
  }
  const reason = reasons[error.code]
  console.error('未完成。' + (reason ? reason + ' ' + error.path : error.message))
  process.exitCode = 1
}
