import { HttpMethod } from '@activepieces/pieces-common';
import { httpClient } from './secure-http';

type ApiPath = '/shorturl';

export async function post(token: string, path: ApiPath, body: Record<string, unknown>): Promise<unknown> {
  const response = await httpClient.sendRequest<unknown>({
    method: HttpMethod.POST,
    url: 'https://api.acedata.cloud' + path,
    headers: {
      Authorization: 'Bearer ' + token,
      Accept: 'application/json',
      'Content-Type': 'application/json',
    },
    body,
  });
  return response.body;
}

export function record(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? value as Record<string, unknown>
    : {};
}
