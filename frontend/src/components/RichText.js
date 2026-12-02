import { h } from 'vue'
import { lines } from '../lib/text.js'

// Renders multi-line text as a bullet list, single-line text as a paragraph
export default {
  name: 'RichText',
  props: { text: { type: String, default: '' } },
  setup(props){
    return () => {
      const ls = lines(props.text)
      if(ls.length > 1) return h('ul', { class: 'bullets' }, ls.map((l, i) => h('li', { key: i }, l)))
      return h('p', null, ls[0] || '')
    }
  }
}
