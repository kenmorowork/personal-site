// Worker entry for the site.
// kenmorozumi.com (old address) and its www form send a 301 to the same
// path and query on jcoreresearch.com. Every other host is served from the
// static build in ./dist via the ASSETS binding, so _redirects and the
// default 404 handling still apply there.
const OLD_HOSTS = new Set(['kenmorozumi.com', 'www.kenmorozumi.com']);
const NEW_HOST = 'jcoreresearch.com';

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (OLD_HOSTS.has(url.hostname)) {
      url.protocol = 'https:';
      url.hostname = NEW_HOST;
      url.port = '';
      return Response.redirect(url.toString(), 301);
    }
    return env.ASSETS.fetch(request);
  },
};
