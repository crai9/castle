/* Execute only the standalone comparison controls from the proposed pages. No DOM network, GPU or writes. */
'use strict'
const fs = require('node:fs')
const vm = require('node:vm')
const assert = require('node:assert/strict')
const { createHash } = require('node:crypto')
const input = JSON.parse(fs.readFileSync(0, 'utf8'))

function exercise(html, modern) {
  const source = html.slice(html.indexOf("'use strict'\nconst DB=")).split('</script>', 1)[0]
  new vm.Script(source)
  const header = source.slice(0, source.indexOf('function layout()'))
  const notes = source.slice(source.indexOf('const link=(file,label)'), source.indexOf("$('details').onclick"))
  assert(header.includes('function configure(') && notes.includes('function notes('))
  const node = () => ({
    dataset: {}, style: {}, classList: {toggle() {}},
    replaceChildren(...children) { this.children = children },
    append() {}, getAttribute(name) { return this[name] }, setAttribute(name, v) { this[name] = v },
    showModal() {}, value: ''
  })
  const elements = new Map()
  const document = {
    createElement: node,
    getElementById(id) {
      if (!elements.has(id)) elements.set(id, node())
      return elements.get(id)
    },
    querySelectorAll() {
      return ['wipe','mix','source','model','edge'].map(mode => Object.assign(node(), {dataset: {mode}}))
    }
  }
  const history = {replaceState(s, t, url) {this.url = url}}
  const result = {states:0, views:0, modes:{}, styles:{}, rigLabels:{}}
  const checksum = createHash('sha256')
  const file = url => new URL(url, input.page).href
  const menus = new Set()
  function verify(frame, state, app) {
    const [key, name, style, mode] = state
    const [actualKey, right, left, rightStyle, actualMode] = app
    assert.deepEqual([...state], [actualKey, right, rightStyle, actualMode])
    const rig = elements.get('rig')
    const stem = style === 'grey' ? 'layout' : 'candidate'
    const model = db.scenes[name]
    const dep = model[stem + 'Rig']
    const physical = model[stem + 'Frames']?.includes(key)
    const label = dep ? (physical ? 'Camera rig ↗' : 'Model rig ↗') : (style==='grey' ? 'Layout ↗' : 'Scene ↗')
    assert.equal(file(rig.href), file(dep || model[stem]))
    assert.equal(new URL(rig.href, input.page).protocol, 'file:')
    if (modern) {
      assert.equal(rig.textContent, label)
      if (dep && physical) assert(rig.title.includes(frame.scene))
    }
    const image = frame.models[name][mode==='edge' ? 'edge' : style][0]
    const ref = (left==='ref' ? frame.ref : frame.models[left][style])[0]
    assert.equal(elements.get('made').src, image)
    assert.equal(elements.get('photo').src, ref)
    const hash = new URLSearchParams(history.url.slice(1))
    for(const [k,v] of Object.entries({view:key, model:name, show:style, left, mode})) assert.equal(hash.get(k),v)
    checksum.update(JSON.stringify([history.url,image,ref]))
    result.states++
    for (const [group,field] of [['modes',mode],['styles',style],['rigLabels',label]]) {
      result[group][field] = (result[group][field] || 0) + 1
    }
    const checkMenu = !menus.has(name)
    menus.add(name)
    return checkMenu
  }
  const context = vm.createContext({URLSearchParams, document, history, location:{hash:''},
    Option:function(label,id){this.value=id;this.label=label}, verify, draw(){}, result})
  const db = JSON.parse(source.split('const DB=')[1].split(';\nconst $')[0])
  const exerciseControls = `
   for (const [view, item] of Object.entries(DB.frames)) {
     result.views++
     for (const [name, assets] of Object.entries(item.models)) {
       for(const type of Object.keys(DB.series)){
         if (!assets[type]) continue
         for (const testMode of ['wipe','mix','source','model','edge']) {
           if (testMode === 'edge' && (!assets.edge || type !== 'solid')) continue
           key=view; rhs=name; style=type; mode=testMode; lhs='ref'
           configure()
           if(verify(item, [view,name,type,testMode], [key,rhs,lhs,style,mode])) {
             notes()
             const m = DB.scenes[name]
             for (const field of ['candidate','layout','candidateRig','layoutRig','candidateProof' ${modern ? ",'layoutProof'" : ""}]) {
                if(m[field] && !$('essay').innerHTML.includes(clean(m[field]))) throw Error(name+' has no menu link for '+field)
             }
           }
         }
       }
     }
   }`
  vm.runInContext(header + '\n' + notes + '\n' + exerciseControls,context,{timeout:20000})
  result.behaviour=checksum.digest('hex')
  return result
}
const before=exercise(input.before,false), after=exercise(input.after,input.after.includes("link(m.layoutProof,'Layout audit')"))
assert.equal(before.behaviour,after.behaviour)
console.log(JSON.stringify(after))
