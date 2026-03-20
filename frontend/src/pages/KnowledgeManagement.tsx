import React, { useState, useEffect } from 'react'
import {
  Card,
  Typography,
  Upload,
  Button,
  Table,
  message,
  Statistic,
  Row,
  Col,
  Space,
  Tag,
  Progress,
} from 'antd'
import {
  InboxOutlined,
  UploadOutlined,
  ReloadOutlined,
  FileTextOutlined,
} from '@ant-design/icons'
import type { UploadProps } from 'antd'
import { useChatStore } from '../stores/chatStore'

const { Title, Text } = Typography
const { Dragger } = Upload

interface KnowledgeStats {
  total_documents: number
  total_chunks: number
  last_updated: string
}

const KnowledgeManagement: React.FC = () => {
  const [stats, setStats] = useState<KnowledgeStats | null>(null)
  const [rebuildLoading, setRebuildLoading] = useState(false)
  const { setKnowledgeStatus } = useChatStore()

  useEffect(() => {
    fetchKnowledgeStatus()
  }, [])

  const fetchKnowledgeStatus = async () => {
    try {
      const response = await fetch('/api/knowledge/status')
      const data = await response.json()
      setStats(data)
      setKnowledgeStatus(data)
    } catch (error) {
      message.error('获取知识库状态失败')
    }
  }

  const handleRebuild = async () => {
    setRebuildLoading(true)
    try {
      const response = await fetch('/api/knowledge/rebuild', {
        method: 'POST',
      })
      const data = await response.json()
      if (data.status === 'success') {
        message.success('知识库重建成功')
        fetchKnowledgeStatus()
      } else {
        message.error('知识库重建失败')
      }
    } catch (error) {
      message.error('知识库重建失败')
    } finally {
      setRebuildLoading(false)
    }
  }

  const uploadProps: UploadProps = {
    name: 'file',
    action: '/api/knowledge/upload',
    accept: '.docx',
    showUploadList: true,
    onChange(info) {
      const { status } = info.file
      if (status === 'done') {
        message.success(`${info.file.name} 上传成功`)
        fetchKnowledgeStatus()
      } else if (status === 'error') {
        message.error(`${info.file.name} 上传失败`)
      }
    },
    beforeUpload(file) {
      const isDocx = file.name.endsWith('.docx')
      if (!isDocx) {
        message.error('只能上传 Word 文档 (.docx)')
      }
      return isDocx || Upload.LIST_IGNORE
    },
  }

  const columns = [
    {
      title: '文档类型',
      dataIndex: 'type',
      key: 'type',
      render: () => (
        <Tag icon={<FileTextOutlined />} color="blue">
          Word 文档
        </Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: () => <Tag color="green">已处理</Tag>,
    },
  ]

  return (
    <div>
      <Title level={2} style={{ marginBottom: 24 }}>
        知识库管理
      </Title>

      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={8}>
          <Card>
            <Statistic
              title="总文档数"
              value={stats?.total_documents || 0}
              prefix={<FileTextOutlined />}
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic
              title="知识片段数"
              value={stats?.total_chunks || 0}
              suffix="个"
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Space direction="vertical" style={{ width: '100%' }}>
              <Text type="secondary">最后更新</Text>
              <Text>
                {stats?.last_updated
                  ? new Date(stats.last_updated).toLocaleString('zh-CN')
                  : '未知'}
              </Text>
            </Space>
          </Card>
        </Col>
      </Row>

      <Card title="文档上传" style={{ marginBottom: 24 }}>
        <Dragger {...uploadProps}>
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
          <p className="ant-upload-hint">
            支持单个或批量上传。仅支持 .docx 格式的 Word 文档。
          </p>
        </Dragger>
      </Card>

      <Card
        title="知识库操作"
        extra={
          <Button
            type="primary"
            icon={<ReloadOutlined />}
            onClick={handleRebuild}
            loading={rebuildLoading}
          >
            重建知识库
          </Button>
        }
      >
        <Table
          columns={columns}
          dataSource={[]}
          pagination={false}
          style={{ marginTop: 16 }}
        />
        <div style={{ marginTop: 24, textAlign: 'center' }}>
          <Text type="secondary">
            知识库包含系统课程和秘课内容，共 {stats?.total_documents || 0} 个文档
          </Text>
        </div>
      </Card>
    </div>
  )
}

export default KnowledgeManagement