package com.henrisusanto.creativeislandhub.data

import com.henrisusanto.creativeislandhub.data.model.GalleryResponse
import com.henrisusanto.creativeislandhub.data.model.YouTubeUrlParser
import com.henrisusanto.creativeislandhub.data.remote.ContentApi
import com.henrisusanto.creativeislandhub.data.repository.ContentRepository
import com.henrisusanto.creativeislandhub.data.repository.ContentResult
import java.io.File
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Validates the real `data.json` in the repository root. */
class DataJsonTest {

    private val json = Json { ignoreUnknownKeys = true }

    private fun dataFile(): File {
        val candidates = listOf(
            File("../../data.json"),
            File("../data.json"),
            File("data.json"),
        )
        return candidates.firstOrNull { it.isFile }
            ?: error("data.json not found. Looked in: ${candidates.map { it.absolutePath }}")
    }

    private fun loadRaw(): GalleryResponse {
        val body = dataFile().readText()
        return json.decodeFromString(GalleryResponse.serializer(), body)
    }

    @Test
    fun `catalog has valid galleries and videos`() {
        val response = loadRaw()

        assertEquals(1, response.version)
        assertTrue("catalog is not empty", response.galleries.isNotEmpty())

        response.galleries.forEach { gallery ->
            assertTrue("gallery ${gallery.id} is not empty", gallery.videos.isNotEmpty())
            assertTrue("gallery id ${gallery.id}", gallery.id.matches(Regex("^[a-z0-9]+(-[a-z0-9]+)*$")))
            assertTrue("gallery title ${gallery.id}", gallery.title.isNotBlank())
            assertNotNull("gallery thumbnail ${gallery.id}", gallery.effectiveThumbnail)
        }

        val galleryIds = response.galleries.map { it.id }
        assertEquals(galleryIds.size, galleryIds.toSet().size)
    }

    @Test
    fun `every video url and thumbnail is valid`() {
        loadRaw().galleries.forEach { gallery ->
            gallery.videos.forEach { video ->
                val urlId = YouTubeUrlParser.parseId(video.youtubeUrl)
                assertEquals("video ${video.title}", video.id, urlId)
                assertTrue("video id ${video.id}", YouTubeUrlParser.isValidId(video.id))
                assertTrue("video title ${video.id}", video.title.isNotBlank())
                val duration = video.durationSeconds
                assertTrue("video duration ${video.id}", duration == null || duration >= 0)
            }

            val thumbnail = gallery.thumbnail.orEmpty()
            assertTrue("thumbnail ${gallery.id}", thumbnail.startsWith("https://i.ytimg.com/vi/"))
            assertTrue(
                "thumbnail ${gallery.id}",
                YouTubeUrlParser.isValidId(thumbnail.substringAfter("/vi/").substringBefore('/')),
            )
        }
    }

    @Test
    fun `repository accepts the real catalog`() = runBlocking {
        val body = dataFile().readText()
        val repository = ContentRepository(
            api = object : ContentApi {
                override suspend fun getContent(url: String): String = body
            },
            contentUrl = "https://raw.githubusercontent.com/susantohenri/sakubers-story/main/data.json",
        )

        val success = repository.loadContent() as ContentResult.Success

        assertTrue("galleries not empty", success.content.galleries.isNotEmpty())
        assertTrue("videos not empty", success.content.galleries.sumOf { it.videos.size } > 0)
    }
}
