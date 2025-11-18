import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { clipsApi, publishingApi } from '../lib/api'
import toast from 'react-hot-toast'
import {
  FilmIcon,
  TrashIcon,
  CloudArrowUpIcon,
  ArrowDownTrayIcon,
} from '@heroicons/react/24/outline'

export default function Clips() {
  const queryClient = useQueryClient()

  const { data: clips, isLoading } = useQuery({
    queryKey: ['clips'],
    queryFn: () => clipsApi.list(),
  })

  const deleteClip = useMutation({
    mutationFn: (id: number) => clipsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clips'] })
      toast.success('Clip deleted')
    },
    onError: () => {
      toast.error('Failed to delete clip')
    },
  })

  const publishClip = useMutation({
    mutationFn: (clipId: number) =>
      publishingApi.publishNow({
        clip_id: clipId,
        platform: 'youtube',
        title: 'Podcast Clip',
        description: 'Check out this clip from our podcast!',
      }),
    onSuccess: () => {
      toast.success('Publishing started')
      queryClient.invalidateQueries({ queryKey: ['clips'] })
    },
    onError: () => {
      toast.error('Failed to publish')
    },
  })

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900">Clips</h1>

      {isLoading ? (
        <div className="mt-6 text-center">Loading...</div>
      ) : clips?.data?.items?.length > 0 ? (
        <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {clips.data.items.map((clip: any) => (
            <div
              key={clip.id}
              className="overflow-hidden rounded-lg bg-white shadow"
            >
              {/* Thumbnail placeholder */}
              <div className="aspect-[9/16] bg-gray-100 flex items-center justify-center">
                {clip.thumbnail_path ? (
                  <img
                    src={`/storage/${clip.thumbnail_path}`}
                    alt=""
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <FilmIcon className="h-16 w-16 text-gray-300" />
                )}
              </div>
              <div className="p-4">
                <h3 className="truncate font-medium text-gray-900">
                  {clip.title}
                </h3>
                <div className="mt-2 flex items-center gap-2 text-sm text-gray-500">
                  <span>
                    {clip.duration ? `${Math.floor(clip.duration)}s` : 'N/A'}
                  </span>
                  <span
                    className={`inline-flex rounded-full px-2 py-0.5 text-xs font-semibold ${
                      clip.render_status === 'completed'
                        ? 'bg-green-100 text-green-800'
                        : clip.render_status === 'failed'
                        ? 'bg-red-100 text-red-800'
                        : 'bg-yellow-100 text-yellow-800'
                    }`}
                  >
                    {clip.render_status}
                  </span>
                </div>
                {clip.is_published && (
                  <div className="mt-2 text-xs text-green-600">
                    Published
                    {clip.views > 0 && ` - ${clip.views} views`}
                  </div>
                )}
                <div className="mt-4 flex justify-between">
                  <div className="flex gap-2">
                    {clip.video_path && (
                      <a
                        href={`/api/clips/${clip.id}/download`}
                        className="rounded bg-gray-100 p-1.5 text-gray-600 hover:bg-gray-200"
                        title="Download"
                      >
                        <ArrowDownTrayIcon className="h-4 w-4" />
                      </a>
                    )}
                    {clip.render_status === 'completed' && !clip.is_published && (
                      <button
                        onClick={() => publishClip.mutate(clip.id)}
                        className="rounded bg-primary-100 p-1.5 text-primary-600 hover:bg-primary-200"
                        title="Publish"
                      >
                        <CloudArrowUpIcon className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                  <button
                    onClick={() => deleteClip.mutate(clip.id)}
                    className="rounded bg-red-100 p-1.5 text-red-600 hover:bg-red-200"
                    title="Delete"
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
          <FilmIcon className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No clips</h3>
          <p className="mt-1 text-sm text-gray-500">
            Process episodes and generate clips from highlights.
          </p>
        </div>
      )}
    </div>
  )
}
