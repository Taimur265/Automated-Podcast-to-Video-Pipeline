import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { podcastsApi, episodesApi } from '../lib/api'
import toast from 'react-hot-toast'
import { ArrowPathIcon, PlayIcon } from '@heroicons/react/24/outline'

export default function PodcastDetail() {
  const { id } = useParams()
  const podcastId = parseInt(id!)
  const queryClient = useQueryClient()

  const { data: podcast, isLoading: podcastLoading } = useQuery({
    queryKey: ['podcast', podcastId],
    queryFn: () => podcastsApi.get(podcastId),
  })

  const { data: episodes, isLoading: episodesLoading } = useQuery({
    queryKey: ['episodes', podcastId],
    queryFn: () => episodesApi.list(podcastId),
  })

  const syncPodcast = useMutation({
    mutationFn: () => podcastsApi.sync(podcastId),
    onSuccess: () => {
      toast.success('Syncing episodes...')
      queryClient.invalidateQueries({ queryKey: ['episodes', podcastId] })
    },
    onError: () => {
      toast.error('Failed to sync')
    },
  })

  const processEpisode = useMutation({
    mutationFn: (episodeId: number) => episodesApi.process(episodeId),
    onSuccess: () => {
      toast.success('Processing started')
      queryClient.invalidateQueries({ queryKey: ['episodes', podcastId] })
    },
    onError: () => {
      toast.error('Failed to start processing')
    },
  })

  if (podcastLoading) {
    return <div>Loading...</div>
  }

  const podcastData = podcast?.data

  return (
    <div>
      {/* Podcast Header */}
      <div className="rounded-lg bg-white p-6 shadow">
        <div className="flex items-start gap-6">
          {podcastData?.artwork_url && (
            <img
              src={podcastData.artwork_url}
              alt=""
              className="h-32 w-32 rounded-lg object-cover"
            />
          )}
          <div className="flex-1">
            <h1 className="text-2xl font-bold text-gray-900">
              {podcastData?.title}
            </h1>
            <p className="mt-1 text-gray-500">
              {podcastData?.author || 'Unknown author'}
            </p>
            <p className="mt-3 text-sm text-gray-600">
              {podcastData?.description}
            </p>
            <div className="mt-4 flex gap-3">
              <button
                onClick={() => syncPodcast.mutate()}
                disabled={syncPodcast.isPending}
                className="inline-flex items-center rounded-md bg-primary-600 px-3 py-2 text-sm font-medium text-white hover:bg-primary-500 disabled:opacity-50"
              >
                <ArrowPathIcon className="mr-2 h-4 w-4" />
                {syncPodcast.isPending ? 'Syncing...' : 'Sync Episodes'}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Episodes */}
      <div className="mt-6">
        <h2 className="text-lg font-medium text-gray-900">
          Episodes ({episodes?.data?.total || 0})
        </h2>
        <div className="mt-4 overflow-hidden rounded-lg bg-white shadow">
          {episodesLoading ? (
            <div className="p-4">Loading episodes...</div>
          ) : episodes?.data?.items?.length > 0 ? (
            <ul className="divide-y divide-gray-200">
              {episodes.data.items.map((episode: any) => (
                <li key={episode.id} className="p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <Link
                        to={`/episodes/${episode.id}`}
                        className="font-medium text-gray-900 hover:text-primary-600"
                      >
                        {episode.title}
                      </Link>
                      <div className="mt-1 flex items-center gap-4 text-sm text-gray-500">
                        {episode.duration && (
                          <span>
                            {Math.floor(episode.duration / 60)} min
                          </span>
                        )}
                        {episode.published_at && (
                          <span>
                            {new Date(episode.published_at).toLocaleDateString()}
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span
                        className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${
                          episode.processing_status === 'completed'
                            ? 'bg-green-100 text-green-800'
                            : episode.processing_status === 'failed'
                            ? 'bg-red-100 text-red-800'
                            : episode.processing_status === 'pending'
                            ? 'bg-gray-100 text-gray-800'
                            : 'bg-yellow-100 text-yellow-800'
                        }`}
                      >
                        {episode.processing_status}
                      </span>
                      {episode.processing_status === 'pending' && (
                        <button
                          onClick={() => processEpisode.mutate(episode.id)}
                          className="rounded bg-primary-600 p-1.5 text-white hover:bg-primary-500"
                          title="Process Episode"
                        >
                          <PlayIcon className="h-4 w-4" />
                        </button>
                      )}
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <div className="p-8 text-center text-gray-500">
              No episodes found. Click "Sync Episodes" to fetch from RSS.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
