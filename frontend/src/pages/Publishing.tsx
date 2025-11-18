import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { publishingApi } from '../lib/api'
import toast from 'react-hot-toast'
import { TrashIcon, CloudArrowUpIcon } from '@heroicons/react/24/outline'

export default function Publishing() {
  const queryClient = useQueryClient()

  const { data: jobs, isLoading } = useQuery({
    queryKey: ['publishing-jobs'],
    queryFn: () => publishingApi.list(),
  })

  const cancelJob = useMutation({
    mutationFn: (id: number) => publishingApi.cancel(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['publishing-jobs'] })
      toast.success('Job cancelled')
    },
    onError: () => {
      toast.error('Failed to cancel job')
    },
  })

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'published':
        return 'bg-green-100 text-green-800'
      case 'failed':
        return 'bg-red-100 text-red-800'
      case 'publishing':
        return 'bg-blue-100 text-blue-800'
      case 'scheduled':
        return 'bg-purple-100 text-purple-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  const getPlatformIcon = (platform: string) => {
    switch (platform) {
      case 'youtube':
        return 'YT'
      case 'tiktok':
        return 'TT'
      case 'instagram':
        return 'IG'
      default:
        return platform.slice(0, 2).toUpperCase()
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900">Publishing Queue</h1>

      {isLoading ? (
        <div className="mt-6 text-center">Loading...</div>
      ) : jobs?.data?.items?.length > 0 ? (
        <div className="mt-6 overflow-hidden rounded-lg bg-white shadow">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Platform
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Content
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                  Scheduled
                </th>
                <th className="px-6 py-3 text-right text-xs font-medium uppercase tracking-wider text-gray-500">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 bg-white">
              {jobs.data.items.map((job: any) => (
                <tr key={job.id}>
                  <td className="whitespace-nowrap px-6 py-4">
                    <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-gray-100 text-xs font-bold text-gray-600">
                      {getPlatformIcon(job.platform)}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <div className="text-sm font-medium text-gray-900">
                      {job.title || `Content #${job.clip_id || job.video_id}`}
                    </div>
                  </td>
                  <td className="whitespace-nowrap px-6 py-4">
                    <span
                      className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${getStatusColor(
                        job.status
                      )}`}
                    >
                      {job.status}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-6 py-4 text-sm text-gray-500">
                    {job.scheduled_time
                      ? new Date(job.scheduled_time).toLocaleString()
                      : job.published_at
                      ? new Date(job.published_at).toLocaleString()
                      : '-'}
                  </td>
                  <td className="whitespace-nowrap px-6 py-4 text-right text-sm font-medium">
                    {job.platform_url && (
                      <a
                        href={job.platform_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="mr-2 text-primary-600 hover:text-primary-900"
                      >
                        View
                      </a>
                    )}
                    {['pending', 'scheduled'].includes(job.status) && (
                      <button
                        onClick={() => cancelJob.mutate(job.id)}
                        className="text-red-600 hover:text-red-900"
                      >
                        Cancel
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="mt-6 text-center">
          <CloudArrowUpIcon className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">
            No publishing jobs
          </h3>
          <p className="mt-1 text-sm text-gray-500">
            Create clips and schedule them for publishing.
          </p>
        </div>
      )}
    </div>
  )
}
