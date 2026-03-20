import React, { useState } from 'react'
import { Layout as AntLayout, Menu, Button, theme } from 'antd'
import { useNavigate, useLocation } from 'react-router-dom'
import { MessageOutlined, BookOutlined, MenuOutlined } from '@ant-design/icons'

const { Header, Sider } = AntLayout

interface LayoutProps {
  children: React.ReactNode
}

const LayoutComponent: React.FC<LayoutProps> = ({ children }) => {
  const [collapsed, setCollapsed] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const {
    token: { colorBgContainer },
  } = theme.useToken()

  const menuItems = [
    {
      key: '/',
      icon: <MessageOutlined />,
      label: '智能问答',
    },
    {
      key: '/knowledge',
      icon: <BookOutlined />,
      label: '知识库管理',
    },
  ]

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key)
  }

  return (
    <AntLayout style={{ minHeight: '100vh' }}>
      <Sider trigger={null} collapsible collapsed={collapsed}>
        <div
          style={{
            height: 64,
            padding: '16px',
            color: 'white',
            fontSize: collapsed ? 14 : 18,
            fontWeight: 'bold',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {collapsed ? '风水AI' : '风水AI问答系统'}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={handleMenuClick}
        />
      </Sider>
      <AntLayout>
        <Header
          style={{
            padding: '0 24px',
            background: colorBgContainer,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            boxShadow: '0 1px 4px rgba(0,21,41,.08)',
          }}
        >
          <Button
            type="text"
            icon={<MenuOutlined />}
            onClick={() => setCollapsed(!collapsed)}
            style={{
              fontSize: '16px',
              width: 64,
              height: 64,
            }}
          />
          <div style={{ fontSize: 18, fontWeight: 500 }}>
            专业风水智能问答系统
          </div>
          <div style={{ width: 64 }} />
        </Header>
        {children}
      </AntLayout>
    </AntLayout>
  )
}

export default LayoutComponent