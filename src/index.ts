import { createPiece } from '@activepieces/pieces-framework';
import { aceAuth } from './lib/auth';
import { shortenUrl } from './lib/actions/short-url';

export const shortUrl = createPiece({
  displayName: 'Short URL',
  description: 'Shorten a public URL for Activepieces through Ace Data Cloud.',
  logoUrl: 'https://cdn.acedata.cloud/4f9642f3b6.svg',
  authors: ['Ace Data Cloud'],
  minimumSupportedRelease: '0.94.0',
  auth: aceAuth,
  actions: [shortenUrl],
  triggers: [],
});
