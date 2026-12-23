// Single source for release facts, used by the site's Releases section and the After Hours lab.
export interface Release { id: string; title: string; label: string; year: string; type: string; cover: string; rotation: number }

export const ARTIST_LINKS = {
  spotify: 'https://open.spotify.com/artist/3zhrErhSD05oqdDKVs8UVR',
  soundcloud: 'https://soundcloud.com/stoleyyyyy',
}

export const releases: Release[] = [
  { id: 'seeking-pleasure', title: 'Seeking Pleasure',  label: "Insomniac's In / Rotation", year: '2025', type: 'Single', cover: '/covers/seeking-pleasure.jpg',  rotation: -4  },
  { id: 'annie', title: 'Annie',             label: 'ClubView Records',        year: '2024', type: 'Single', cover: '/covers/annie.jpg',              rotation: 3   },
  { id: 'push-that', title: 'Push That',         label: 'Catch & Release Records', year: '2024', type: 'Single', cover: '/covers/push-that.jpg',          rotation: -2  },
  { id: 'brrr', title: 'Brrr',              label: 'Independent',             year: '2023', type: 'Single', cover: '/covers/brrr.jpg',               rotation: 5   },
  { id: 'kilimanjaro', title: 'Kilimanjaro',       label: 'Independent',             year: '2023', type: 'Single', cover: '/covers/kilimanjaro.jpg',        rotation: -6  },
  { id: 'forget-her', title: 'Forget Her',        label: 'Independent',             year: '2023', type: 'Single', cover: '/covers/forget-her.jpg',         rotation: 2   },
  { id: 'yesu', title: 'Yesu',              label: 'Independent',             year: '2023', type: 'Single', cover: '/covers/yesu.jpg',               rotation: -3  },
  { id: 'let-it-whip', title: 'Let It Whip',       label: 'Independent',             year: '2023', type: 'Single', cover: '/covers/let-it-whip.jpg',        rotation: 6   },
  { id: 'here-we-go-again', title: 'Here We Go Again',  label: 'Independent',             year: '2023', type: 'Single', cover: '/covers/here-we-go-again.jpg',   rotation: -5  },
  { id: 'lies-to-be-told', title: 'Lies to be Told',   label: 'Independent',             year: '2022', type: 'Single', cover: '/covers/lies-to-be-told.jpg',    rotation: 4   },
  { id: 'back-to-the-funk', title: 'Back to the Funk',  label: 'Independent',             year: '2022', type: 'Single', cover: '/covers/back-to-the-funk.jpg',   rotation: -2  },
  { id: 'slave', title: 'Slave',             label: 'Independent',             year: '2022', type: 'Single', cover: '/covers/slave.jpg',              rotation: 7   },
  { id: 'shake-that-thang', title: 'Shake That Thang!', label: 'Independent',             year: '2022', type: 'Single', cover: '/covers/shake-that-thang.jpg',   rotation: -4  },
]
