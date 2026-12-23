# Posting procedure (run by the scheduled task, 17:07 and 22:07 UTC)

1. `schedule.json` lists 28 slots (`publish_at`, UTC). Take the earliest slot with `publish_at` <= now and `tiktok_posted` false.
2. TikTok: Windsor `tiktok_organic_create_video_post`, account `_000gVslA1JeUdwLUF1VGNfTOUi8Hnafj1kW`, `video_url` = slot `url`, `caption` = slot `caption`. Then set `tiktok_posted` true.
3. YouTube (only if `youtube_upload` true and `youtube_video_id` empty; Windsor free plan allows 1 upload/day):
   Windsor `youtube_upload_video`, account `234671`, `video_url` = `url`, `title`, `description` = `youtube_description`,
   `tags`, `category_id` "20", `made_for_kids` false, `privacy_status` "public". Store the returned id in `youtube_video_id`.
4. Commit and push `schedule.json` to `main`.
5. Only one slot per run. If a post fails, write the error into the slot's `error` field, push, and stop.
