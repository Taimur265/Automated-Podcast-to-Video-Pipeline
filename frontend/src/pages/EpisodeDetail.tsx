import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  episodesApi,
  transcriptionsApi,
  highlightsApi,
  videosApi,
} from '../lib/api'
import toast from 'react-hot-toast'
import {
  PlayIcon,
  FilmIcon,
  CheckIcon,
  XMarkIcon,
} from '@heroicons/react/24/outline'

export default function EpisodeDetail() {
  const { id } = useParams()
  const episodeId = parseInt(id!)
  const queryClient = useQueryClient()
  const [selectedHighlights, setSelectedHighlights] = useState<number[]>([])

  const { data: episode, isLoading: episodeLoading } = useQuery({
    queryKey: ['episode', episodeId],
    queryFn: () => episodesApi.get(episodeId),
  })

  const { data: transcription } = useQuery({
    queryKey: ['transcription', episodeId],
    queryFn: () => transcriptionsApi.get(episodeId),
    enabled: episode?.data?.processing_status === 'completed',
  })

  const { data: highlights } = useQuery({
    queryKey: ['highlights', episodeId],
    queryFn: () => highlightsApi.list(episodeId),
    enabled: episode?.data?.processing_status === 'completed',
  })

  const processEpisode = useMutation({
    mutationFn: () => episodesApi.process(episodeId),
    onSuccess: () => {
      toast.success('Processing started')
      queryClient.invalidateQueries({ queryKey: ['episode', episodeId] })
    },
    onError: () => {
      toast.error('Failed to start processing')
    },
  })

  const generateVideo = useMutation({
    mutationFn: (format: string) =>
      videosApi.generate({
        episode_id: episodeId,
        video_type: 'full_episode',
        video_format: format,
      }),
    onSuccess: () => {
      toast.success('Video generation started')
    },
    onError: () => {
      toast.error('Failed to start video generation')
    },
  })

  const approveHighlight = useMutation({
    mutationFn: (highlightId: number) =>
      highlightsApi.update(highlightId, { is_approved: true }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['highlights', episodeId] })
    },
  })

  const generateClip = useMutation({
    mutationFn: (highlightId: number) =>
      highlightsApi.generateClip(highlightId, 'portrait'),
    onSuccess: () => {
      toast.success('Clip generation started')
      queryClient.invalidateQueries({ queryKey: ['highlights', episodeId] })
    },
    onError: () => {
      toast.error('Failed to generate clip')
    },
  })

  if (episodeLoading) {
    return <div>Loading...</div>
  }

  const episodeData = episode?.data

  return (
    <div>
      {/* Episode Header */}
      <div className="rounded-lg bg-white p-6 shadow">
        <h1 className="text-2xl font-bold text-gray-900">{episodeData?.title}</h1>
        <div className="mt-2 flex items-center gap-4 text-sm text-gray-500">
          {episodeData?.duration && (
            <span>{Math.floor(episodeData.duration / 60)} minutes</span>
          )}
          <span
            className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${
              episodeData?.processing_status === 'completed'
                ? 'bg-green-100 text-green-800'
                : episodeData?.processing_status === 'failed'
                ? 'bg-red-100 text-red-800'
                : 'bg-yellow-100 text-yellow-800'
            }`}
          >
            {episodeData?.processing_status}
          </span>
        </div>
        <p className="mt-3 text-sm text-gray-600">{episodeData?.description}</p>

        <div className="mt-4 flex gap-3">
          {episodeData?.processing_status === 'pending' && (
            <button
              onClick={() => processEpisode.mutate()}
              disabled={processEpisode.isPending}
              className="inline-flex items-center rounded-md bg-primary-600 px-3 py-2 text-sm font-medium text-white hover:bg-primary-500 disabled:opacity-50"
            >
              <PlayIcon className="mr-2 h-4 w-4" />
              Process Episode
            </button>
          )}
          {episodeData?.processing_status === 'completed' && (
            <>
              <button
                onClick={() => generateVideo.mutate('landscape')}
                className="inline-flex items-center rounded-md bg-primary-600 px-3 py-2 text-sm font-medium text-white hover:bg-primary-500"
              >
                <FilmIcon className="mr-2 h-4 w-4" />
                Generate Video
              </button>
            </>
          )}
        </div>
      </div>

      {/* Transcription */}
      {transcription?.data && (
        <div className="mt-6 rounded-lg bg-white p-6 shadow">
          <h2 className="text-lg font-medium text-gray-900">Transcription</h2>
          <div className="mt-4 flex gap-4 text-sm text-gray-500">
            <span>Language: {transcription.data.detected_language}</span>
            <span>Words: {transcription.data.word_count}</span>
            <span>Speakers: {transcription.data.num_speakers}</span>
          </div>
          {transcription.data.keywords && (
            <div className="mt-4">
              <h3 className="text-sm font-medium text-gray-700">Keywords</h3>
              <div className="mt-2 flex flex-wrap gap-2">
                {transcription.data.keywords.slice(0, 10).map((keyword: string) => (
                  <span
                    key={keyword}
                    className="rounded-full bg-gray-100 px-2 py-1 text-xs text-gray-600"
                  >
                    {keyword}
                  </span>
                ))}
              </div>
            </div>
          )}
          <div className="mt-4">
            <h3 className="text-sm font-medium text-gray-700">Summary</h3>
            <p className="mt-2 text-sm text-gray-600">
              {transcription.data.generated_summary || 'No summary available'}
            </p>
          </div>
        </div>
      )}

      {/* Highlights */}
      {highlights?.data?.items && highlights.data.items.length > 0 && (
        <div className="mt-6 rounded-lg bg-white p-6 shadow">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-medium text-gray-900">
              Detected Highlights ({highlights.data.total})
            </h2>
          </div>
          <ul className="mt-4 divide-y divide-gray-200">
            {highlights.data.items.map((highlight: any) => (
              <li key={highlight.id} className="py-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span
                        className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${
                          highlight.highlight_type === 'funny'
                            ? 'bg-yellow-100 text-yellow-800'
                            : highlight.highlight_type === 'insightful'
                            ? 'bg-blue-100 text-blue-800'
                            : 'bg-purple-100 text-purple-800'
                        }`}
                      >
                        {highlight.highlight_type}
                      </span>
                      <span className="text-sm text-gray-500">
                        {Math.floor(highlight.start_time / 60)}:
                        {String(Math.floor(highlight.start_time % 60)).padStart(2, '0')}
                        {' - '}
                        {Math.floor(highlight.end_time / 60)}:
                        {String(Math.floor(highlight.end_time % 60)).padStart(2, '0')}
                      </span>
                      <span className="text-sm text-gray-500">
                        Score: {(highlight.viral_score * 100).toFixed(0)}%
                      </span>
                    </div>
                    {highlight.quote_text && (
                      <p className="mt-2 text-sm text-gray-600">
                        "{highlight.quote_text}"
                      </p>
                    )}
                  </div>
                  <div className="ml-4 flex items-center gap-2">
                    {!highlight.is_approved && !highlight.is_rejected && (
                      <button
                        onClick={() => approveHighlight.mutate(highlight.id)}
                        className="rounded bg-green-100 p-1.5 text-green-600 hover:bg-green-200"
                        title="Approve"
                      >
                        <CheckIcon className="h-4 w-4" />
                      </button>
                    )}
                    {highlight.is_approved && !highlight.clip_generated && (
                      <button
                        onClick={() => generateClip.mutate(highlight.id)}
                        className="rounded bg-primary-100 p-1.5 text-primary-600 hover:bg-primary-200"
                        title="Generate Clip"
                      >
                        <FilmIcon className="h-4 w-4" />
                      </button>
                    )}
                    {highlight.clip_generated && (
                      <span className="text-xs text-green-600">Clip created</span>
                    )}
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
