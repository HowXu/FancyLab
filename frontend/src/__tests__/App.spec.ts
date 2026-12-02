import { describe, it, expect } from 'vitest'

import { mount } from '@vue/test-utils'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import App from '../App.vue'

describe('App', () => {
  it('renders the page matched by the router', async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/labs', component: { render: () => h('h1', '实验室列表') } }],
    })
    await router.push('/labs')
    const wrapper = mount(App, { global: { plugins: [router] } })
    expect(wrapper.get('h1').text()).toBe('实验室列表')
    wrapper.unmount()
  })
})
