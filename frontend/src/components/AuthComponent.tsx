'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'

interface AuthComponentProps {
  onAuthenticated: () => void
}

export default function AuthComponent({ onAuthenticated }: AuthComponentProps) {
  const [isLoading, setIsLoading] = useState(false)
  const router = useRouter()

  useEffect(() => {
    // Check for auth callback
    const urlParams = new URLSearchParams(window.location.search)
    const token = urlParams.get('token')

    if (token) {
      localStorage.setItem('token', token)
      // Clean up URL
      window.history.replaceState({}, document.title, window.location.pathname)
      onAuthenticated()
    }
  }, [onAuthenticated])

  const handleGoogleLogin = async () => {
    setIsLoading(true)
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/auth/google`)
      const data = await response.json()

      if (data.authorization_url) {
        window.location.href = data.authorization_url
      }
    } catch (error) {
      console.error('Error initiating Google login:', error)
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8">
        <div>
          <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
            Jump AI Assistant
          </h2>
          <p className="mt-2 text-center text-sm text-gray-600">
            AI-powered financial advisor assistant
          </p>
        </div>
        <div className="mt-8 space-y-6">
          <div>
            <button
              onClick={handleGoogleLogin}
              disabled={isLoading}
              className="group relative w-full flex justify-center py-2 px-4 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
            >
              {isLoading ? 'Connecting...' : 'Sign in with Google'}
            </button>
          </div>
          <div className="text-center">
            <p className="text-xs text-gray-500">
              Connect your Gmail, Google Calendar, and HubSpot accounts to get started
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}