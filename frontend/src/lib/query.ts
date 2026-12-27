import {
  keepPreviousData,
  QueryClient,
  useMutation,
  useQuery,
  useQueryClient,
  type UseQueryOptions,
} from '@tanstack/react-query'
import { useToast } from '@/components/toast'
import { ApiError, get, toApiError, type Params } from './api'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 20_000,
      // A 4xx answer will not change on a second attempt.
      retry: (count, error) => count < 2 && !(error instanceof ApiError && error.status >= 400 && error.status < 500),
    },
  },
})

/** Read an API path. The query key is [path, params], so useAction can refresh by path. */
export function useGet<T>(
  path: string,
  params?: Params,
  options?: Omit<UseQueryOptions<T, ApiError>, 'queryKey' | 'queryFn'>,
) {
  const clean = Object.fromEntries(Object.entries(params ?? {}).filter(([, value]) => value !== undefined && value !== ''))
  return useQuery<T, ApiError>({
    queryKey: [path, clean],
    queryFn: () => get<T>(path, clean as Params),
    placeholderData: params ? (keepPreviousData as never) : undefined,
    ...options,
  })
}

export function refresh(client: QueryClient, ...paths: string[]) {
  return client.invalidateQueries({
    predicate: ({ queryKey }) => paths.some((path) => String(queryKey[0]).startsWith(path)),
  })
}

interface ActionOptions<Result, Input> {
  /** Path prefixes to reload, such as '/requests/'. */
  refresh?: string[]
  /** Toast shown when it works. */
  success?: string | ((result: Result, input: Input) => string)
  onDone?: (result: Result, input: Input) => void
  /** Forms show errors next to the fields, so they turn the toast off. */
  quiet?: boolean
}

/** Write to the API, then reload what changed and tell the person what happened. */
export function useAction<Input = void, Result = unknown>(
  run: (input: Input) => Promise<Result>,
  { refresh: paths = [], success, onDone, quiet }: ActionOptions<Result, Input> = {},
) {
  const client = useQueryClient()
  const toast = useToast()
  return useMutation<Result, ApiError, Input>({
    mutationFn: async (input) => {
      try {
        return await run(input)
      } catch (error) {
        throw toApiError(error)
      }
    },
    onSuccess: (result, input) => {
      if (paths.length) void refresh(client, ...paths)
      if (success) toast.good(typeof success === 'function' ? success(result, input) : success)
      onDone?.(result, input)
    },
    onError: (error) => {
      if (!quiet) toast.bad(error.message)
    },
  })
}
