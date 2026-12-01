import { createAction, Property } from '@activepieces/pieces-framework';
import { aceAuth } from '../auth';
import { post, record } from '../client';

function webUrl(value: unknown): string {
  const message = 'Enter an absolute HTTP or HTTPS URL without embedded credentials.';
  if (typeof value !== 'string') throw new Error(message);
  const input = value.trim();
  if (!input || /[\s\\]/u.test(input) || !URL.canParse(input)) throw new Error(message);
  const parsed = new URL(input);
  if (!['http:', 'https:'].includes(parsed.protocol) || !parsed.hostname || parsed.username || parsed.password) {
    throw new Error(message);
  }
  return input;
}

export const shortenUrl = createAction({
  name: 'shorten_url',
  displayName: 'Shorten URL',
  description: 'Create a shareable short link from one public webpage URL.',
  auth: aceAuth,
  props: {
    destinationUrl: Property.LongText({ displayName: 'Destination URL', required: true,
      description: 'One public HTTP or HTTPS URL intended for sharing.' }),
  },
  async run({ auth, propsValue }) {
    const result = record(await post(auth.secret_text, '/shorturl', { content: webUrl(propsValue.destinationUrl) }));
    if (result.success !== true) throw new Error('Ace Data Cloud did not return a short link. Check the original request record.');
    try {
      return { shortUrl: webUrl(record(result.data).url) };
    } catch {
      throw new Error('Ace Data Cloud did not return a valid short link. Check the original request record.');
    }
  },
});
