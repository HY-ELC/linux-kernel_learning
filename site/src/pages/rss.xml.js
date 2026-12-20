import rss from '@astrojs/rss';
import { getCollection } from 'astro:content';

export async function GET(context) {
  const posts = (await getCollection('blog')).sort((a, b) =>
    b.data.pubDate.localeCompare(a.data.pubDate) || a.id.localeCompare(b.id)
  );
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');

  return rss({
    title: '嵌入式 Linux & 端侧 AI 工程笔记',
    description: '记录 x86 底层内核、现代 C++、Linux 驱动、RK3588 端侧部署与 AI 工程工具链的一手实操与踩坑复盘。',
    site: context.site,
    items: posts.map((post) => ({
      title: post.data.title,
      pubDate: new Date(`${post.data.pubDate}T00:00:00+08:00`),
      description: post.data.description,
      link: `${base}/posts/${post.id}/`,
      categories: [post.data.category],
    })),
    customData: '<language>zh-cn</language>',
  });
}
