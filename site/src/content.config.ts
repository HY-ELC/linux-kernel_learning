import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const blog = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/blog' }),
  schema: z.object({
    title: z.string(),
    pubDate: z.string(),
    category: z.string(),
    categoryOrder: z.string().default('99'),
    description: z.string(),
    wordCount: z.number().default(0),
    readMinutes: z.number().default(1),
    sourcePath: z.string().optional(),
    env: z.string().optional(),
    project: z.string().optional(),
  }),
});

export const collections = { blog };
