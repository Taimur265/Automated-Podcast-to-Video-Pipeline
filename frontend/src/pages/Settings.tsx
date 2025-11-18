import { useAuthStore } from '../stores/authStore'
import toast from 'react-hot-toast'

export default function Settings() {
  const { user, logout } = useAuthStore()

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900">Settings</h1>

      {/* Account Info */}
      <div className="mt-6 rounded-lg bg-white p-6 shadow">
        <h2 className="text-lg font-medium text-gray-900">Account</h2>
        <dl className="mt-4 space-y-4">
          <div>
            <dt className="text-sm font-medium text-gray-500">Email</dt>
            <dd className="mt-1 text-sm text-gray-900">{user?.email}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Name</dt>
            <dd className="mt-1 text-sm text-gray-900">
              {user?.full_name || 'Not set'}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Subscription</dt>
            <dd className="mt-1 text-sm text-gray-900">
              {user?.subscription_tier}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Usage</dt>
            <dd className="mt-1 text-sm text-gray-900">
              {user?.episodes_processed} / {user?.monthly_limit} episodes this
              month
            </dd>
          </div>
        </dl>
      </div>

      {/* API Keys */}
      <div className="mt-6 rounded-lg bg-white p-6 shadow">
        <h2 className="text-lg font-medium text-gray-900">API Integrations</h2>
        <p className="mt-2 text-sm text-gray-500">
          Connect your accounts to enable automatic publishing.
        </p>
        <div className="mt-4 space-y-4">
          <div className="flex items-center justify-between rounded-lg border border-gray-200 p-4">
            <div className="flex items-center">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-red-100 text-sm font-bold text-red-600">
                YT
              </span>
              <div className="ml-3">
                <p className="text-sm font-medium text-gray-900">YouTube</p>
                <p className="text-xs text-gray-500">Not connected</p>
              </div>
            </div>
            <button
              onClick={() => toast('YouTube integration coming soon!')}
              className="rounded-md bg-gray-100 px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-200"
            >
              Connect
            </button>
          </div>
          <div className="flex items-center justify-between rounded-lg border border-gray-200 p-4">
            <div className="flex items-center">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-black text-sm font-bold text-white">
                TT
              </span>
              <div className="ml-3">
                <p className="text-sm font-medium text-gray-900">TikTok</p>
                <p className="text-xs text-gray-500">Not connected</p>
              </div>
            </div>
            <button
              onClick={() => toast('TikTok integration coming soon!')}
              className="rounded-md bg-gray-100 px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-200"
            >
              Connect
            </button>
          </div>
        </div>
      </div>

      {/* Danger Zone */}
      <div className="mt-6 rounded-lg border border-red-200 bg-red-50 p-6">
        <h2 className="text-lg font-medium text-red-800">Danger Zone</h2>
        <p className="mt-2 text-sm text-red-600">
          These actions are irreversible. Please be certain.
        </p>
        <div className="mt-4">
          <button
            onClick={logout}
            className="rounded-md bg-red-600 px-3 py-2 text-sm font-medium text-white hover:bg-red-700"
          >
            Log Out
          </button>
        </div>
      </div>
    </div>
  )
}
