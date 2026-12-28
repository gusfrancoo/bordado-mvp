import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import { ConverterPage } from '@/modules/conversor/converter-page'

const queryClient = new QueryClient({
  defaultOptions: {
    // The local backend is reachable even when the browser reports no internet connection.
    queries: { networkMode: 'always', retry: false, refetchOnWindowFocus: false, refetchOnReconnect: false },
    mutations: { networkMode: 'always', retry: false, gcTime: 0 },
  },
})

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConverterPage />
    </QueryClientProvider>
  )
}
