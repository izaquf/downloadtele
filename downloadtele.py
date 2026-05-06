#
#	@utor izaquf
#	Python
#
#	Download files from Telegram

# pip install telethon tabulate

import os
import sys
import asyncio
import argparse
from tabulate import tabulate
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat, User
from telethon.errors import (
	SessionPasswordNeededError,
	FloodWaitError,
	ChannelPrivateError,
	ChatAdminRequiredError
)

class TeleDownload():
	def __init__(self, apiID, apiHash, sessionName='session_downloadtele'):
		self.apiID = apiID
		self.apiHash = apiHash
		self.sessionName = sessionName
		self.client = None
		self.downloadInterrupted = False

	async def __aenter__(self):
		# startClient
		self.client = TelegramClient(self.sessionName, self.apiID, self.apiHash)
		await self.client.start()
		return self

	async def __aexit__(self, exc_type, exc, tb):
		# disconnectClient
		if self.client:
			await self.client.disconnect()

	async def checkGC(self, chatID):
		# Check the chat or group ID
		try:
			return await self.client.get_entity(chatID)
		except ValueError:
			try:
				# Try using the username; if it starts with @
				if isinstance(chatID, str) and chatID.startswith('@'):
					return await self.client.get_entity(chatID)

				# Numeric ID
				if isinstance(chatID, str) and chatID.lstrip('-').isdigit():
					numIDGC = int(chatID)
					# Prefix -100 for supergroups
					if numIDGC < 0:
						return await self.client.get_entity(numIDGC)
					else:
						return await self.client.get_entity(int(f"-100{chatID}"))

				# Research dialogues
				async for dialog in self.client.iter_dialogs():
					if str(dialog.id) == chatID or dialog.name == chatID:
						return dialog.entity

			except Exception as error:
				#logger.error(f"Failed to resolve chat.: {error}")
				raise ValueError(f"The chat was not found: {chatID}")
				#pass

	async def listChats(self):
		# List all chats, groups, and channels
		print("\n🔍 Listing all chats\n")

		# Store the data in a table
		tableData = []

		async for dialog in self.client.iter_dialogs():
			entity = dialog.entity


			# Chat type
			if isinstance(entity, Channel):
				chatType = "CHANNEL" if entity.broadcast else "GROUP"
			elif isinstance(entity, Chat):
				chatType = "GROUP"
			elif isinstance(entity, User):
				chatType = "PRIVATE"
			else:
				chatType = "UNKNOWN"

			# ID format for groups or channels
			chatID = entity.id
			if isinstance(entity, (Channel, Chat)):
				chatID = f"-{abs(chatID)}" if not entity.broadcast else f"-100{abs(chatID)}"

			# Is there an invitation link available?
			username = f"@{entity.username}" if hasattr(entity, 'username') and entity.username else "No link"		

			# Add the data to the table
			tableData.append([
				chatType,
				dialog.name, # Full name
				str(chatID),
				username
			])

			# Table headers
			headers = ["TYPE", "NAME", "ID", "LINK"]

			# View the table
			print(tabulate(tableData, headers=headers, tablefmt="grid"))
			print(f"\nTotal number of chats listed: {len(tableData)}")

	def checkFileName(self, fileName):
		invalidChars = '<>:"/\\|?*'
		return ''.join([char if char not in invalidChars else '_' for char in fileName])

	async def downloadFiles(self, chatID, downFolder=None):
		# Download files from a group or channel

		# Does chat exist?
		try:
			chat = await self.checkGC(chatID)
		except Exception as error:
			print(f"❌ Error: Chat not found. Check the ID. ({error})")
			return

		downDir = downFolder or self.checkFileName(f"{chat.title}") # Folder to save files

		try:
			os.makedirs(downDir, exist_ok=True)
			if not os.path.isdir(downDir):
				raise Exception(f"The directory could not be created or accessed: {downDir}")
		except Exception as error:
			print(f"❌ Failed to create the directory: {downDir} | Error: {error}")
			return

		print(f"✅ Connected! Monitoring the chat: {chat.title}")
		print(f"📁 Download folder: {os.path.abspath(downDir)}")

		# Full message capture in the chat
		totalMsgs = await self.client.get_messages(chat, limit=1)
		totalCount = totalMsgs.total
		print(f"📂 Total messages in the channel: {totalCount}")

		# Download all messages from oldest to newest
		offsetId = 0
		batchSize = 100  # Number of messages per batch
		downloadedFiles = 0
		skippedFiles = 0
		failedDownloads = 0

		try:
			while True:
				messages = await self.client.get_messages(
					chat,
					limit=batchSize,
					offset_id=offsetId,
					reverse=True # Oldest first
				)

				if not messages:
					break

				for message in messages:
					if not message.file:
						continue

					# File name
					fileName = os.path.join(
						downDir,
						self.checkFileName(message.file.name or f"{message.id}{message.file.ext or 'bin'}")
					)

					# If the file already exists
					if os.path.exists(fileName):
						fileSize = os.path.getsize(fileName)
						if fileSize == message.file.size:
							print(f"⏭️ The file already exists: {fileName}")
							downloadedFiles+=1 # Then add + 1
							skippedFiles+=1
							continue
						else:
							os.remove(fileName)

					print(f"⬇️ Downloading ({downloadedFiles+1}/{totalCount}): {os.path.basename(fileName)}")

					# Download the file
					try:
						tempFileName = fileName + '.tmp'

						os.makedirs(os.path.dirname(tempFileName), exist_ok=True)

						# Remove the temporary file, if one exists
						if os.path.exists(tempFileName):
							os.remove(tempFileName)

						
						def progressCallbackDown(downBytes, totalBytes):
							print(f"\r📥 Progress: {downBytes/totalBytes:.2%}", end="", flush=True)

						# temporary download
						await self.client.download_media(
							message,
							file=tempFileName,
							progress_callback=progressCallbackDown,
						)

						if not os.path.exists(tempFileName):
							raise Exception("Temporary file not created")

						# Size check
						if os.path.getsize(tempFileName) == message.file.size:
							os.rename(tempFileName, fileName)
							print(f"\n✅ Download completed: {fileName}")
							downloadedFiles+=1
						else:
							raise Exception("Incompatible file size")

					except Exception as error:
						if os.path.exists(tempFileName):
							try:
								os.remove(tempFileName)
							except Exception as error:
								print(f"\n⚠️ Error clearing temporary file: {error}")
						print(f"\n❌ Name: {fileName} | Error when downloading: {error}")
						failedDownloads+=1

				# Update the offset to the next page
				if len(messages) < batchSize:
					break
				offsetId = messages[-1].id

		except KeyboardInterrupt:
			self.downloadInterrupted = True
		except Exception as error:
			print(f"\n❌ Error during download: {error}")
		finally:
			print(f"\n\nDownloads report:")
			print(f"✅ Downloaded successfully: {downloadedFiles}")
			print(f"⏭️ Skipped (already existed): {skippedFiles}")
			print(f"❌ Download failures: {failedDownloads}")

			if self.downloadInterrupted:
				print(f"\n⚠️ Some downloads may be incomplete!")

def usage():
	print(r"""
Usage: downloadtele.py [-h]

Commands
	-id     Telegram API ID
	-hash   Telegram Hash API
	-gc     Group or channel ID for downloading files
	-lgc    List all chats, groups, or channels
	--p     Custom folder for download
	--ns    Delete session after execution

Examples
	python3 downloadtele.py -id 999 -hash 999 -lgc
	python3 downloadtele.py -id 999 -hash 999 -lgc --ns
	python3 downloadtele.py -id 999 -hash 999 -gc -100999
	python3 downloadtele.py -id 999 -hash 999 -gc -100999 --p "./name"
	python3 downloadtele.py -id 999 -hash 999 -gc -100999 --ns
	""")

def main():
	if len(sys.argv) <= 1:
		usage()
		sys.exit(1)

	parse = argparse.ArgumentParser(description="Telegram Downloader - Download files from groups or channels")

	parse.add_argument("-id", type=int, required=True, help="Telegram API ID")
	parse.add_argument("-hash", type=str, required=True, help="Telegram hash API")
	parse.add_argument("-gc", type=str, help="Group or channel ID for downloading files")
	parse.add_argument("-lgc", action="store_true", help="List all chats, groups, or channels")
	parse.add_argument("--p", type=str, help="Custom folder for downloads")
	parse.add_argument("--ns", action="store_true", help="Delete session after execution")
	args = parse.parse_args()

	async def Td():
		async with TeleDownload(args.id, args.hash) as td:
			if args.lgc:
				await td.listChats()
			elif args.gc:
				await td.downloadFiles(args.gc, args.p)
			else:
				Usage()

	try:
		asyncio.run(Td())
	except KeyboardInterrupt:
		print("\n⚠️ [CTRL] + [C]")
	finally:
		if args.ns:
			sessionFile = 'session_downloadtele.session'
			if os.path.exists(sessionFile):
				os.remove(sessionFile)
				print(f"\n✅ Session removed: {sessionFile}")

if __name__ == "__main__":
	main()