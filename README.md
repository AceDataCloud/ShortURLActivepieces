# Short URL for Activepieces

Create a shareable short link from a public HTTP or HTTPS URL with an Ace Data Cloud application key. The action returns `shortUrl` for a later step.

## Install and connect

1. In a workspace that allows custom Pieces, install `@acedatacloud/piece-short-url` from npm. The minimum supported Activepieces release is 0.94.0.
2. Import [Short URL quickstart](examples/short-url-quickstart.json) or add the **Shorten URL** action manually. Create a connection using a General application key with Short URL access. [Ace Data Cloud applications](https://platform.acedata.cloud/console/applications?utm_source=activepieces&utm_medium=referral&utm_campaign=evergreen)
3. Set **Destination URL** to a public page you intend to share, such as `https://example.org/article?view=full#start`, and run the action once. The request keeps the complete destination including query and fragment. [Short URL API](https://platform.acedata.cloud/documents/shorturl)

Each invocation sends one API request and may use Credits. Check the original request record before retrying an uncertain result. The sample disables automatic retries. Anyone with the returned short link can follow it. Keep credential-bearing URLs out of this workflow. [Ace Data Cloud privacy policy](https://platform.acedata.cloud/privacy)

## Development

Run `npm ci`, `npm test` and `npm pack --dry-run`. The official CE smoke test installs the publisher archive and runs it against synthetic HTTPS data.
