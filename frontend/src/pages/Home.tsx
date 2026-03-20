import React from 'react'
import { Typography } from 'antd'
import ChatInterface from '../components/ChatInterface'

const { Title } = Typography

const Home: React.FC = () => {
  return (
    <div>
      <Title level={2} style={{ marginBottom: 24 }}>
        风水智能问答
      </Title>
      <ChatInterface />
    </div>
  )
}

export default Home