import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { podcastsApi } from '../lib/api'
import toast from 'react-hot-toast'
import { PlusIcon, RssIcon, TrashIcon } from '@heroicons/react/24/outline'

export default function Podcasts() {
  const [showAddModal, setShowAddModal] = useState(false)
  const [rssUrl, setRssUrl] = useState('')
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['podcasts'],
    queryFn: () => podcastsApi.list(),
  })

  const createFromRss = useMutation({
    mutationFn: (url: string) => podcastsApi.createFromRss(url),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] })
      toast.success('Podcast added successfully!')
      setShowAddModal(false)
      setRssUrl('')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to add podcast')
    },
  })

  const deletePodcast = useMutation({
    mutationFn: (id: number) => podcastsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] })
      toast.success('Podcast deleted')
    },
    onError: () => {
      toast.error('Failed to delete podcast')
    },
  })

  const handleAddPodcast = (e: React.FormEvent) => {
    e.preventDefault()
    if (rssUrl) {
      createFromRss.mutate(rssUrl)
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Podcasts</h1>
        <button
          onClick={() => setShowAddModal(true)}
          className="inline-flex items-center rounded-md bg-primary-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-primary-500"
        >
          <PlusIcon className="mr-2 h-4 w-4" />
          Add Podcast
        </button>
      </div>

      {isLoading ? (
        <div className="mt-6 text-center">Loading...</div>
      ) : data?.data?.items?.length > 0 ? (
        <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {data.data.items.map((podcast: any) => (
            <div
              key={podcast.id}
              className="overflow-hidden rounded-lg bg-white shadow"
            >
              <div className="p-6">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <Link
                      to={`/podcasts/${podcast.id}`}
                      className="text-lg font-medium text-gray-900 hover:text-primary-600"
                    >
                      {podcast.title}
                    </Link>
                    <p className="mt-1 text-sm text-gray-500">
                      {podcast.author || 'Unknown author'}
                    </p>
                  </div>
                  {podcast.artwork_url && (
                    <img
                      src={podcast.artwork_url}
                      alt=""
                      className="ml-4 h-16 w-16 rounded-lg object-cover"
                    />
                  )}
                </div>
                <p className="mt-3 line-clamp-2 text-sm text-gray-600">
                  {podcast.description || 'No description'}
                </p>
                <div className="mt-4 flex items-center justify-between">
                  <span className="text-sm text-gray-500">
                    {podcast.total_episodes} episodes
                  </span>
                  <button
                    onClick={() => deletePodcast.mutate(podcast.id)}
                    className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-red-500"
                  >
                    <TrashIcon className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="mt-6 text-center">
          <RssIcon className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No podcasts</h3>
          <p className="mt-1 text-sm text-gray-500">
            Add a podcast from its RSS feed to get started.
          </p>
        </div>
      )}

      {/* Add Podcast Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl">
            <h2 className="text-lg font-medium text-gray-900">Add Podcast</h2>
            <form onSubmit={handleAddPodcast} className="mt-4">
              <label className="block text-sm font-medium text-gray-700">
                RSS Feed URL
              </label>
              <input
                type="url"
                value={rssUrl}
                onChange={(e) => setRssUrl(e.target.value)}
                placeholder="https://example.com/feed.xml"
                required
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
              />
              <div className="mt-4 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="rounded-md border border-gray-300 px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={createFromRss.isPending}
                  className="rounded-md bg-primary-600 px-3 py-2 text-sm font-medium text-white hover:bg-primary-500 disabled:opacity-50"
                >
                  {createFromRss.isPending ? 'Adding...' : 'Add Podcast'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
