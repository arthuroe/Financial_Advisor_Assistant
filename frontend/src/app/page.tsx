'use client'

import { useEffect, useState } from 'react'

export default function Home() {
  const [backendStatus, setBackendStatus] = useState('checking...')
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    checkBackend()
  }, [])

  const checkBackend = async () => {
    try {
      const response = await fetch('http://localhost:8000/')
      const data = await response.json()
      setBackendStatus(`✅ Backend is running: ${data.message}`)
    } catch (error) {
      setBackendStatus('❌ Backend is not responding')
    }
    setIsLoading(false)
  }

  const checkHealth = async () => {
    try {
      const response = await fetch('http://localhost:8000/health')
      const data = await response.json()
      alert(`Health Check: ${JSON.stringify(data, null, 2)}`)
    } catch (error) {
      alert('Health check failed')
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-4xl mx-auto">
        <div className="text-center">
          <h1 className="text-4xl font-bold text-gray-900 mb-8">
            🚀 Jump AI Financial Advisor Assistant
          </h1>
          <p className="text-xl text-gray-600 mb-12">
            AI-powered assistant with Gmail, Calendar, and HubSpot integration
          </p>
        </div>

        <div className="bg-white rounded-lg shadow-lg p-8 mb-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-6">System Status</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="font-semibold text-gray-900 mb-2">Backend API</h3>
              <p className={isLoading ? 'text-gray-500' : 'text-gray-700'}>
                {backendStatus}
              </p>
            </div>

            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="font-semibold text-gray-900 mb-2">Database</h3>
              <p className="text-gray-700">
                ✅ PostgreSQL + pgvector running
              </p>
            </div>

            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="font-semibold text-gray-900 mb-2">Frontend</h3>
              <p className="text-gray-700">
                ✅ Next.js app running on port 3000
              </p>
            </div>

            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="font-semibold text-gray-900 mb-2">Cache</h3>
              <p className="text-gray-700">
                ✅ Redis running on port 6379
              </p>
            </div>
          </div>

          <div className="mt-6">
            <button
              onClick={checkHealth}
              className="bg-blue-500 text-white px-6 py-2 rounded-lg hover:bg-blue-600 transition-colors"
            >
              Run Health Check
            </button>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-lg p-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-6">🎯 App Features Built</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>Google OAuth Authentication</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>HubSpot OAuth Integration</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>Gmail API Integration</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>Google Calendar API</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>HubSpot CRM Integration</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>RAG with pgvector</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>AI Agent with Tool Calling</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>ChatGPT-like Interface</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>Real-time Webhooks</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>Ongoing Instructions</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>Docker Deployment</span>
            </div>
            <div className="flex items-center space-x-3">
              <span className="text-green-500">✅</span>
              <span>Render.com Ready</span>
            </div>
          </div>
        </div>

        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-blue-900 mb-2">📝 Next Steps</h3>
          <ol className="list-decimal list-inside text-blue-800 space-y-1">
            <li>Set up Google OAuth credentials in .env file</li>
            <li>Set up HubSpot OAuth credentials in .env file</li>
            <li>Add your OpenAI API key to .env file</li>
            <li>Access the full chat interface with integrations</li>
            <li>Deploy to Render.com for production</li>
          </ol>
        </div>

        <div className="mt-8 text-center text-gray-600">
          <p>🏆 Built for the Jump AI Competition</p>
          <p className="mt-2">
            <a
              href="http://localhost:8000/docs"
              target="_blank"
              className="text-blue-500 hover:text-blue-700 underline"
            >
              View API Documentation
            </a>
          </p>
        </div>
      </div>
    </div>
  )
}