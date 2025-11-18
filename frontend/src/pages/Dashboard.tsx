import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { podcastsApi, episodesApi, clipsApi } from '../lib/api'
import {
  MicrophoneIcon,
  FilmIcon,
  PlayCircleIcon,
  ArrowTrendingUpIcon,
} from '@heroicons/react/24/outline'

export default function Dashboard() {
  const { data: podcasts } = useQuery({
    queryKey: ['podcasts'],
    queryFn: () => podcastsApi.list(1, 5),
  })

  const { data: episodes } = useQuery({
    queryKey: ['episodes-recent'],
    queryFn: () => episodesApi.list(undefined, 1, 5),
  })

  const { data: clips } = useQuery({
    queryKey: ['clips-recent'],
    queryFn: () => clipsApi.list(),
  })

  const stats = [
    {
      name: 'Total Podcasts',
      value: podcasts?.data?.total || 0,
      icon: MicrophoneIcon,
    },
    {
      name: 'Total Episodes',
      value: episodes?.data?.total || 0,
      icon: PlayCircleIcon,
    },
    {
      name: 'Generated Clips',
      value: clips?.data?.total || 0,
      icon: FilmIcon,
    },
    {
      name: 'This Month',
      value: '0 views',
      icon: ArrowTrendingUpIcon,
    },
  ]

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>

      {/* Stats */}
      <div className="mt-6 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <div
            key={stat.name}
            className="overflow-hidden rounded-lg bg-white px-4 py-5 shadow sm:p-6"
          >
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <stat.icon className="h-8 w-8 text-primary-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="truncate text-sm font-medium text-gray-500">
                    {stat.name}
                  </dt>
                  <dd className="text-lg font-semibold text-gray-900">
                    {stat.value}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Podcasts */}
      <div className="mt-8">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-medium text-gray-900">Recent Podcasts</h2>
          <Link
            to="/podcasts"
            className="text-sm font-medium text-primary-600 hover:text-primary-500"
          >
            View all
          </Link>
        </div>
        <div className="mt-4 overflow-hidden rounded-lg bg-white shadow">
          {podcasts?.data?.items?.length > 0 ? (
            <ul className="divide-y divide-gray-200">
              {podcasts.data.items.map((podcast: any) => (
                <li key={podcast.id}>
                  <Link
                    to={`/podcasts/${podcast.id}`}
                    className="block px-4 py-4 hover:bg-gray-50"
                  >
                    <div className="flex items-center justify-between">
                      <div className="truncate">
                        <p className="truncate font-medium text-gray-900">
                          {podcast.title}
                        </p>
                        <p className="text-sm text-gray-500">
                          {podcast.total_episodes} episodes
                        </p>
                      </div>
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <div className="p-8 text-center">
              <MicrophoneIcon className="mx-auto h-12 w-12 text-gray-400" />
              <h3 className="mt-2 text-sm font-medium text-gray-900">
                No podcasts yet
              </h3>
              <p className="mt-1 text-sm text-gray-500">
                Get started by adding your first podcast.
              </p>
              <div className="mt-6">
                <Link
                  to="/podcasts"
                  className="inline-flex items-center rounded-md bg-primary-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-primary-500"
                >
                  Add Podcast
                </Link>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Recent Episodes */}
      <div className="mt-8">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-medium text-gray-900">Recent Episodes</h2>
        </div>
        <div className="mt-4 overflow-hidden rounded-lg bg-white shadow">
          {episodes?.data?.items?.length > 0 ? (
            <ul className="divide-y divide-gray-200">
              {episodes.data.items.map((episode: any) => (
                <li key={episode.id}>
                  <Link
                    to={`/episodes/${episode.id}`}
                    className="block px-4 py-4 hover:bg-gray-50"
                  >
                    <div className="flex items-center justify-between">
                      <div className="truncate">
                        <p className="truncate font-medium text-gray-900">
                          {episode.title}
                        </p>
                        <p className="text-sm text-gray-500">
                          {episode.processing_status}
                        </p>
                      </div>
                      <div className="ml-2 flex-shrink-0">
                        <span
                          className={`inline-flex rounded-full px-2 text-xs font-semibold leading-5 ${
                            episode.processing_status === 'completed'
                              ? 'bg-green-100 text-green-800'
                              : episode.processing_status === 'failed'
                              ? 'bg-red-100 text-red-800'
                              : 'bg-yellow-100 text-yellow-800'
                          }`}
                        >
                          {episode.processing_status}
                        </span>
                      </div>
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <div className="p-8 text-center text-gray-500">
              No episodes processed yet
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
