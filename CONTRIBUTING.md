# Adding to the cookbook

Notes to myself, and to anyone who sends a pull request.

## Adding a standalone recipe

1. Pick the topic. If none of the five fits, that is a signal worth thinking about before inventing a sixth — see [Choosing a topic](#choosing-a-topic).
2. Make the folder and copy the template:

   ```bash
   mkdir -p topics/<topic>/recipes/<recipe-slug>
   cp templates/recipe.md topics/<topic>/recipes/<recipe-slug>/README.md
   ```

3. Write it. Put code in `topics/<topic>/recipes/<recipe-slug>/scripts/` and toy data in `.../data/`.
4. Add a row to the topic's `README.md` table, and a row to **All recipes** in the root `README.md`.

Slugs are lowercase with hyphens and describe the problem, not the tool: `reading-blastx-coordinates`, not `blast-notes`.

## Adding a series

A series is for material that only makes sense in order. Four to six episodes is a good size; more than that is probably two series.

```
topics/<topic>/series/<series-slug>/
├── README.md            what the series builds, and the episode list
├── 01-<slug>/README.md  one folder per episode
├── 02-<slug>/README.md
└── <package>/           code the episodes share, if any
```

Episodes are numbered because order matters. Code shared across episodes sits at the series root, not inside an episode folder; code used by one episode only sits in that folder.

## Choosing a topic

| Topic | The reader's question |
| --- | --- |
| `virus-biology` | What is this virus, and how does it work? |
| `virus-genomics` | What is in this sequence? |
| `viromes-and-microbiomes` | What is in this community, and how do its members interact? |
| `statistics` | Is this difference real? |
| `data-and-submission` | How do I deposit this so it is still usable in five years? |
| `computational-skills` | How do I build and run the thing that answers the question? |

A recipe belongs to exactly one topic. If it seems to belong to two, file it under the question the reader is actually asking, and use a tag for the other.

## Tags

Tags are for anything that cuts across topics. `microbiome` is the main one: a recipe about phage–host interactions in milk is a virome recipe tagged `microbiome`, and so is a recipe about host-read removal that happens to sit in computational skills. Others in use: `blast`, `annotation`, `statistics`, `metadata`, `submission`, `ai`, `python`, `nextflow`, `hpc`, `literature`.

Tags live in the README tables. They are not folders, and a recipe is never filed in two places.

## The index

Both index tables are maintained by hand for now. When the collection passes about ten recipes, replace them with a manifest and a build script:

- `index.yaml` — one entry per recipe: title, path, topic, tags, level, time, status
- `tools/build_index.py` — regenerates the tables in the root and topic READMEs from it

That is the point at which hand-editing starts producing stale links, and not before.

## Checklist before committing

- [ ] Every command in the recipe has been run, and the output shown is the real output
- [ ] Anything that could not be run says so, in place of the output
- [ ] Tool versions stated
- [ ] Links checked, including the links back to the topic and the index
- [ ] Code lives in a `scripts/` folder, not pasted into the Markdown
- [ ] The topic README and the root README both list the new recipe
- [ ] No caches or `.DS_Store` in the commit
