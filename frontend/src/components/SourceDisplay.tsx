import React from 'react'
import { Card, Tag, Space } from 'antd'
import { FileTextOutlined } from '@ant-design/icons'

interface SourceInfo {
  title: string
  file: string
  similarity: number
}

interface SourceDisplayProps {
  sources: SourceInfo[]
}

const SourceDisplay: React.FC<SourceDisplayProps> = ({ sources }) => {
  const getSimilarityColor = (similarity: number) => {
    if (similarity > 0.8) return 'green'
    if (similarity > 0.6) return 'blue'
    if (similarity > 0.4) return 'orange'
    return 'default'
  }

  return (
    <Card
      title={
        <Space>
          <FileTextOutlined />
          参考来源
        </Space>
      }
      size="small"
      style={{ margin: '0 20px 20px' }}
    >
      <Space direction="vertical" style={{ width: '100%' }}>
        {sources.map((source, index) => (
          <div key={index} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <div style={{ fontWeight: 500 }}>{source.title}</div>
              <div style={{ fontSize: 12, color: '#999' }}>{source.file}</div>
            </div>
            <Tag color={getSimilarityColor(source.similarity)}>
              {Math.round(source.similarity * 100)}%
            </Tag>
          </div>
        ))}
      </Space>
    </Card>
  )
}

export default SourceDisplay