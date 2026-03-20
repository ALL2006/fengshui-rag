import React from 'react'
import { Routes, Route } from 'react-router-dom'
import { Layout } from 'antd'
import LayoutComponent from './components/Layout'
import Home from './pages/Home'
import KnowledgeManagement from './pages/KnowledgeManagement'
import './App.css'

const { Content } = Layout

function App() {
  return (
    <Layout className="app-layout">
      <LayoutComponent>
        <Content className="app-content">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/knowledge" element={<KnowledgeManagement />} />
          </Routes>
        </Content>
      </LayoutComponent>
    </Layout>
  )
}

export default App