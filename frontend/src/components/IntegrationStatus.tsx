'use client'

import { useState, useEffect } from 'react'
import { CheckCircle, XCircle, RefreshCw, Settings } from 'lucide-react'

interface IntegrationStatusProps {
  user: any
}

interface StatusData {
  google_connected: boolean
  hubspot_connected: boolean
  emails_synced: number
  hubspot_records_synced: number
  ready_for_chat: boolean
}

export default function IntegrationStatus({ user }: IntegrationStatusProps) {
  const [status, setStatus] = useState<StatusData | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isSyncing, setIsSyncing] = useState(false)

  useEffect(() => {
    fetchStatus()
  }, [])

  const fetchStatus = async () => {
    try {
      const token = localStorage.getItem('token')
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/integrations/status`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })

      if (response.ok) {
        const data = await response.json()
        setStatus(data)
      }
    } catch (error) {
      console.error('Error fetching status:', error)
    }
    setIsLoading(false)
  }

  const handleHubSpotConnect = async () => {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/auth/hubspot`)
      const data = await response.json()

      if (data.authorization_url) {
        window.location.href = data.authorization_url
      }
    } catch (error) {
      console.error('Error connecting HubSpot:', error)
    }
  }

  const handleSync = async () => {
    setIsSyncing(true)
    try {
      const token = localStorage.getItem('token')
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/integrations/sync`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })

      if (response.ok) {
        // Wait a bit then refresh status
        setTimeout(() => {
          fetchStatus()
          setIsSyncing(false)
        }, 3000)
      }
    } catch (error) {
      console.error('Error syncing data:', error)
      setIsSyncing(false)
    }
  }

  const handleInitialImport = async () => {
    setIsSyncing(true)
    try {
      const token = localStorage.getItem('token')
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/integrations/initial-import`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })

      if (response.ok) {
        // Wait a bit then refresh status
        setTimeout(() => {
          fetchStatus()
          setIsSyncing(false)
        }, 5000)
      }
    } catch (error) {
      console.error('Error starting initial import:', error)
      setIsSyncing(false)
    }
  }

  if (isLoading) {
    return (
      <div className="bg-white rounded-lg shadow-sm border p-6">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-3/4 mb-4"></div>
          <div className="space-y-3">
            <div className="h-3 bg-gray-200 rounded"></div>
            <div className="h-3 bg-gray-200 rounded w-5/6"></div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border">
      <div className="p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-medium text-gray-900">Integrations</h3>
          <Settings className="w-5 h-5 text-gray-400" />
        </div>

        <div className="space-y-4">
          {/* Google Integration */}
          <div className="flex items-center justify-between">
            <div className="flex items-center">
              {status?.google_connected ? (
                <CheckCircle className="w-5 h-5 text-green-500 mr-2" />
              ) : (
                <XCircle className="w-5 h-5 text-red-500 mr-2" />
              )}
              <span className="text-sm font-medium">Google (Gmail & Calendar)</span>
            </div>
            <span className="text-xs text-gray-500">
              {status?.google_connected ? 'Connected' : 'Not connected'}
            </span>
          </div>

          {/* HubSpot Integration */}
          <div className="flex items-center justify-between">
            <div className="flex items-center">
              {status?.hubspot_connected ? (
                <CheckCircle className="w-5 h-5 text-green-500 mr-2" />
              ) : (
                <XCircle className="w-5 h-5 text-red-500 mr-2" />
              )}
              <span className="text-sm font-medium">HubSpot CRM</span>
            </div>
            {!status?.hubspot_connected ? (
              <button
                onClick={handleHubSpotConnect}
                className="text-xs bg-blue-500 text-white px-2 py-1 rounded hover:bg-blue-600"
              >
                Connect
              </button>
            ) : (
              <span className="text-xs text-gray-500">Connected</span>
            )}
          </div>

          {/* Data Status */}
          {status?.google_connected && (
            <div className="border-t pt-4">
              <div className="text-sm font-medium mb-2">Data Synced</div>
              <div className="space-y-2 text-xs text-gray-600">
                <div className="flex justify-between">
                  <span>Emails</span>
                  <span>{status.emails_synced}</span>
                </div>
                {status.hubspot_connected && (
                  <div className="flex justify-between">
                    <span>HubSpot Records</span>
                    <span>{status.hubspot_records_synced}</span>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Sync Actions */}
          {status?.google_connected && (
            <div className="border-t pt-4 space-y-2">
              {status.emails_synced === 0 && status.hubspot_records_synced === 0 ? (
                <button
                  onClick={handleInitialImport}
                  disabled={isSyncing}
                  className="w-full bg-green-500 text-white text-sm py-2 px-3 rounded hover:bg-green-600 disabled:opacity-50 flex items-center justify-center"
                >
                  {isSyncing ? (
                    <RefreshCw className="w-4 h-4 animate-spin mr-2" />
                  ) : null}
                  {isSyncing ? 'Importing...' : 'Start Initial Import'}
                </button>
              ) : (
                <button
                  onClick={handleSync}
                  disabled={isSyncing}
                  className="w-full bg-blue-500 text-white text-sm py-2 px-3 rounded hover:bg-blue-600 disabled:opacity-50 flex items-center justify-center"
                >
                  {isSyncing ? (
                    <RefreshCw className="w-4 h-4 animate-spin mr-2" />
                  ) : null}
                  {isSyncing ? 'Syncing...' : 'Sync Data'}
                </button>
              )}
            </div>
          )}

          {/* Ready Status */}
          <div className="border-t pt-4">
            <div className="flex items-center">
              {status?.ready_for_chat ? (
                <CheckCircle className="w-4 h-4 text-green-500 mr-2" />
              ) : (
                <XCircle className="w-4 h-4 text-red-500 mr-2" />
              )}
              <span className="text-sm">
                {status?.ready_for_chat ? 'Ready to chat!' : 'Setup incomplete'}
              </span>
            </div>
            {!status?.ready_for_chat && (
              <p className="text-xs text-gray-500 mt-1">
                Connect all integrations to start using the AI assistant
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}