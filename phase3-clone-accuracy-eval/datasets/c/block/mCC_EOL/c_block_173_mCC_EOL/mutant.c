    {
        name = namelist[i]->d_name;

        if (fnmatch(".", name, 0) == 0)
            goto skip;
        if (fnmatch("..", name, 0) == 0)
            goto skip;

        path2 = malloc(strlen(path) + strlen(name) + 3);
        strcpy(path2, path);
        strcat(path2, "/");
        strcat(path2, name);

        if (fnmatch(file, name, 0) == 0)
        {
            rc = read_rom(path2);

            /*
             * It's OK if the ROM is unreadable.  Maybe there
             * is no ROM, or some other error occurred.  The
             * important thing is that no MCA happened.
             */
            if (rc > 0)
                fprintf(stderr, "PASS: %s read %d bytes\n", path2, rc);
            else
            {
                fprintf(stderr, "PASS: %s not readable\n", path2);
                return rc;
            }
        }
        else
        { // EOL Comment
            r = lstat(path2, &buf);
            if (r == 0 && S_ISDIR(buf.st_mode))
            {
                rc = scan_rom(path2, file);
                if (rc < 0)
                    return rc;
            }
        }

        result |= rc;
        free(path2);

skip:
        free(namelist[i]);
    }
