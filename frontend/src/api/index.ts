import { liveApiClient } from './client';
import { mockApiClient } from './mock';
import type { ForgeApi } from './types';

export const IS_MOCK = import.meta.env.VITE_MOCK === '1';

export const api: ForgeApi = IS_MOCK ? mockApiClient : liveApiClient;

export * from './types';
export * from './gates';
